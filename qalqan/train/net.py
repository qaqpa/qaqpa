"""Сеть: эмбеддинги → остаточные свёртки с расширением → своё внимание для каждого класса.

Оценка класса — сумма вкладов токенов, поэтому можно показать строку, из-за которой сработала модель.
Выходы: 0 — «функцию исправляли из-за уязвимости»; 1…K — классы по настоящим CVE; K+1…2K — классы по известным опасным приёмам.
"""

from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as F

DIL = (1, 2, 4, 8, 16, 1)


class Net(nn.Module):
    def __init__(self, vocab: int, langs: int, outs: int, d: int = 144, drop: float = 0.2):
        super().__init__()
        self.emb = nn.Embedding(vocab, d, padding_idx=0)
        nn.init.normal_(self.emb.weight, std=0.02)
        self.lang = nn.Embedding(langs, d)
        nn.init.normal_(self.lang.weight, std=0.02)
        self.norm = nn.ModuleList(nn.LayerNorm(d) for _ in DIL)
        self.conv = nn.ModuleList(nn.Conv1d(d, d, 5, padding=2 * k, dilation=k, groups=d) for k in DIL)
        self.mix = nn.ModuleList(nn.Linear(d, d * 2) for _ in DIL)
        self.out = nn.ModuleList(nn.Linear(d, d) for _ in DIL)
        self.last = nn.LayerNorm(d)
        self.query = nn.Linear(d, outs)
        self.value = nn.Linear(d, outs)
        self.mlm = nn.Linear(d, d)
        self.bias = nn.Parameter(torch.zeros(vocab))
        self.p = drop

    def drop(self, h: torch.Tensor) -> torch.Tensor:
        """Выключает целые каналы на всю функцию: для CPU в разы дешевле обычного dropout."""
        if not self.training:
            return h
        return h * (torch.rand(h.shape[0], 1, h.shape[2]) >= self.p).float() / (1 - self.p)

    def encode(self, x: torch.Tensor, lang: torch.Tensor) -> torch.Tensor:
        m = (x > 0).unsqueeze(-1).float()
        h = self.drop(self.emb(x) * 12 + self.lang(lang)[:, None] * 12) * m
        for norm, conv, mix, out in zip(self.norm, self.conv, self.mix, self.out):
            a, g = mix(conv((norm(h) * m).transpose(1, 2)).transpose(1, 2)).chunk(2, -1)
            h = (h + self.drop(out(F.relu(a) * torch.sigmoid(g)))) * m
        return self.last(h)

    def forward(self, x: torch.Tensor, lang: torch.Tensor, attention: bool = False):
        h = self.encode(x, lang)
        q = self.query(h).masked_fill((x == 0).unsqueeze(-1), -1e4)
        a = torch.softmax(q, 1)
        z = (a * self.value(self.drop(h))).sum(1)
        return (z, a) if attention else z

    def predict_masked(self, x: torch.Tensor, lang: torch.Tensor, at: torch.Tensor) -> torch.Tensor:
        h = self.mlm(self.encode(x, lang)[at])
        return h @ self.emb.weight.T + self.bias
