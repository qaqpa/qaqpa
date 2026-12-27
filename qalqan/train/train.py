"""Обучение: python train/train.py data.jsonl.gz КАТАЛОГ [минуты_предобучения] [эпохи]

1. предобучение на угадывании пропущенных токенов (все функции обучающей части);
2. дообучение: уязвимая версия функции против исправленной и против обычных функций;
3. оценка на пакетах, которых модель не видела, и запись весов для numpy.
"""

from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import average_precision_score, roc_auc_score
from torch.nn import functional as F

import data as D
import synth
from net import DIL, Net

torch.manual_seed(1)
rnd = random.Random(1)
VOCAB, SYNTH, IMPLANT = 12000, 5000, 26000
K = len(D.NAMES)


def say(*a):
    print(*a, flush=True)


def batches(items: list[int], length, size: int, shuffle: bool = True):
    """Батчи из функций похожей длины — меньше пустого места."""
    items = list(items)
    if shuffle:
        rnd.shuffle(items)
    out = []
    for i in range(0, len(items), size * 40):
        part = sorted(items[i : i + size * 40], key=length)
        out += [part[j : j + size] for j in range(0, len(part), size)]
    if shuffle:
        rnd.shuffle(out)
    return out


def pad(seqs: list[np.ndarray]) -> torch.Tensor:
    m = max(8, max(len(s) for s in seqs))
    x = np.zeros((len(seqs), m), np.int64)
    for i, s in enumerate(seqs):
        x[i, : len(s)] = s
    return torch.from_numpy(x)


def main() -> None:
    src, dest = sys.argv[1], Path(sys.argv[2])
    pre_min = float(sys.argv[3]) if len(sys.argv) > 3 else 25
    epochs = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    dest.mkdir(parents=True, exist_ok=True)
    rows = D.read(src)
    for r in rows:
        r["split"] = D.bucket(D.owner(r))
    say("строк", len(rows), {s: sum(r["split"] == s for r in rows) for s in ("train", "val", "test")})

    # один пример = функция; pair хранит номера «до» и «после»
    ex: list[dict] = []
    pairs: list[tuple[int, int]] = []
    ref = {s: set() for s in ("train", "val", "test")}

    def put(code, r, kind, y, w):
        t = D.tokens(code, r["lang"])
        ex.append({"t": t, "l": D.LANGS.index(r["lang"]), "k": kind, "y": y, "w": w, "s": r["split"], "eco": r["eco"], "cwes": r.get("cwes")})
        return len(ex) - 1

    train_seen = set()
    rows.sort(key=lambda r: r["split"] != "train")
    zero = np.zeros(len(D.NAMES), np.float32)
    for r in rows:
        if r["split"] == "train" and r["kind"] == "pair" and r["n"] > 8 and not r["hint"]:
            continue  # в выпуске много правок, и непонятно, какая из них закрыла уязвимость
        key = " ".join(D.tokens(r["old"], r["lang"]))
        if r["split"] == "train":
            whole = key + "|" + " ".join(D.tokens(r["new"], r["lang"])) if r["kind"] == "pair" else key
            if whole in train_seen:
                continue  # то же исправление в другой ветке релизов
            train_seen |= {key, whole}
        elif key in train_seen or key in ref[r["split"]]:
            continue  # копия чужого кода
        ref[r["split"]].add(key)
        if r["kind"] == "pair":
            w = 1.0 if r["hint"] else 1 / math.sqrt(r["n"])
            a = put(r["old"], r, "bad", D.label(r["cwes"]), w)
            if r["split"] == "train":
                ex[a]["hot"] = D.changed(r["old"], r["new"], r["lang"])
            pairs.append((a, put(r["new"], r, "fixed", zero, w * 0.6)))
        else:
            put(r["old"], r, "other", zero, 0.6)
    hosts = [r for r in rows if r["split"] == "train" and r["kind"] == "other"]
    for r in synth.make(SYNTH) + synth.implanted(hosts, IMPLANT):
        r |= {"split": "train"}
        if r["kind"] == "other":
            put(r["old"], r, "other", zero, 0.5)
            continue
        y = zero.copy()
        y[D.NAMES.index(r["cls"])] = 1
        a = put(r["old"], r, "bad", y, 1.0)
        ex[a]["hot"] = D.changed(r["old"], r["new"], r["lang"])
        pairs.append((a, put(r["new"], r, "fixed", zero, 1.0)))
    if (dest / "pre.pt").exists():
        vocab = json.load(open(dest / "vocab.json"))
    else:
        vocab = D.build_vocab([e["t"] for e in ex if e["s"] == "train"], VOCAB)
    for e in ex:
        e["x"] = D.encode(e["t"], vocab)
        del e["t"]
    nv = len(vocab) + D.HASHED
    say("примеров", len(ex), "пар", len(pairs), "словарь", nv)
    json.dump(vocab, open(dest / "vocab.json", "w"), ensure_ascii=False)
    net = Net(nv, len(D.LANGS), 1 + 2 * K)
    say("параметров", sum(p.numel() for p in net.parameters()))
    size = lambda i: len(ex[i]["x"])  # noqa: E731

    # ── 1. предобучение ── (готовое берём из pre.pt)
    if (dest / "pre.pt").exists():
        old = torch.load(dest / "pre.pt")
        now = net.state_dict()
        net.load_state_dict({k: v for k, v in old.items() if v.shape == now[k].shape}, strict=False)
        pre_min = 0
    ids = [i for i, e in enumerate(ex) if e["s"] == "train" and e["eco"] != "synth" and len(e["x"]) >= 20]
    opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=0.01)
    t0, step, run = time.time(), 0, 0.0
    while time.time() - t0 < pre_min * 60:
        for b in batches(ids, size, 64):
            part = (time.time() - t0) / (pre_min * 60)
            if part >= 1:
                break
            for g in opt.param_groups:
                g["lr"] = 2e-3 * min(1, (step + 1) / 200) * (0.05 + 0.95 * (1 - part))
            x = pad([ex[i]["x"][:256] for i in b])
            lang = torch.tensor([ex[i]["l"] for i in b])
            at = (torch.rand(x.shape) < 0.15) & (x > 0)
            target = x[at]
            x = x.masked_fill(at & (torch.rand(x.shape) < 0.9), 1)
            loss = F.cross_entropy(net.predict_masked(x, lang, at), target)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            run = loss.item() if step == 0 else run * 0.98 + loss.item() * 0.02
            step += 1
            if step % 200 == 0:
                say(f"  предобучение: шаг {step}, потери {run:.3f}, {time.time() - t0:.0f} с")
    torch.save(net.state_dict(), dest / "pre.pt")

    # ── 2. дообучение ──
    tp = [k for k, (a, _) in enumerate(pairs) if ex[a]["s"] == "train"]
    other = [i for i, e in enumerate(ex) if e["s"] == "train" and e["k"] == "other"]

    def score(idx: list[int]) -> np.ndarray:
        net.eval()
        out = np.zeros((len(idx), 1 + 2 * K), np.float32)
        order = sorted(range(len(idx)), key=lambda j: size(idx[j]))
        with torch.no_grad():
            for i in range(0, len(order), 128):
                part = order[i : i + 128]
                out[part] = net(pad([ex[idx[j]]["x"] for j in part]), torch.tensor([ex[idx[j]]["l"] for j in part])).numpy()
        net.train()
        return out

    def evaluate(split: str, clean: bool = False) -> dict:
        """clean — только надёжные пары: функция названа в описании уязвимости или в выпуске изменены 1–2 функции."""
        ps = [(a, b) for a, b in pairs if ex[a]["s"] == split and (not clean or ex[a]["w"] > 0.7)]
        o = [i for i, e in enumerate(ex) if e["s"] == split and e["k"] == "other"]
        sa, sb, so = score([a for a, _ in ps]), score([b for _, b in ps]), score(o)
        y = np.r_[np.ones(len(sa)), np.zeros(len(so))]
        s = np.r_[sa[:, 0], so[:, 0]]
        lb, lo = np.array([size(a) for a, _ in ps]), np.array([size(i) for i in o])
        base = roc_auc_score(y, np.r_[lb, lo])  # насколько хорошо угадывает одна только длина
        # сравнение при одинаковой длине: для каждой уязвимой берём обычную функцию ближайшей длины
        near = np.argsort(np.abs(lo[None] - lb[:, None]), 1)[:, :3]
        m = {"pairs": len(ps), "others": len(o), "auc": roc_auc_score(y, s), "ap": average_precision_score(y, s), "share": float(y.mean()),
             "auc_len_only": base, "win_same_len": float((sa[:, :1] > so[near, 0]).mean()), "win_fixed": float((sa[:, 0] > sb[:, 0]).mean())}
        cls = {}
        Y = np.stack([ex[a]["y"] for a, _ in ps])
        for k, n in enumerate(D.NAMES):
            if Y[:, k].sum() >= 15:
                cls[n] = {"n": int(Y[:, k].sum()), "auc_vs_other": roc_auc_score(np.r_[Y[:, k], np.zeros(len(so))][np.r_[Y[:, k] > 0, np.ones(len(so), bool)]], np.r_[sa[:, 1 + k], so[:, 1 + k]][np.r_[Y[:, k] > 0, np.ones(len(so), bool)]]),
                          "auc_between": roc_auc_score(Y[:, k], sa[:, 1 + k] - sa[:, 1:1 + K].max(1) * 0.5)}
        m["top1"] = float(np.mean([Y[i, sa[i, 1:1 + K].argmax()] for i in range(len(ps)) if Y[i].any()]))
        m["top3"] = float(np.mean([Y[i, np.argsort(-sa[i, 1:1 + K])[:3]].max() for i in range(len(ps)) if Y[i].any()]))
        m["classes"] = cls
        return m

    opt = torch.optim.AdamW([{"params": [p for n, p in net.named_parameters() if n.startswith(("query", "value"))], "k": 1.0},
                             {"params": [p for n, p in net.named_parameters() if not n.startswith(("query", "value"))], "k": 0.35}], 1e-3, weight_decay=0.03)
    nb, step = 24, 0
    drill, live = [k for k in tp if ex[pairs[k][0]]["eco"] == "synth"], [k for k in tp if ex[pairs[k][0]]["eco"] != "synth"]
    total = epochs * ((len(drill) + len(live) // 2) // nb)
    for ep in range(epochs):
        t1, run = time.time(), 0.0
        # настоящих пар берём половину за эпоху: их метки шумные
        for b in batches(drill + rnd.sample(live, len(live) // 2), lambda k: size(pairs[k][0]), nb):
            f = min(1, (step + 1) / 200) * max(0.03, 1 - step / total)
            for g in opt.param_groups:
                g["lr"] = 1e-3 * f * g["k"]
            a, c = [pairs[k][0] for k in b], [pairs[k][1] for k in b]
            # обычные функции похожей длины: иначе сеть выучит «длинная = уязвимая»
            med = size(a[len(a) // 2])
            o = sorted(rnd.sample(other, min(len(other), 400)), key=lambda i: abs(size(i) - med))[: len(b) * 2]
            idx = a + c + o
            x = pad([ex[i]["x"] for i in idx])
            z, att = net(x, torch.tensor([ex[i]["l"] for i in idx]), attention=True)
            w = torch.tensor([ex[i]["w"] for i in idx], dtype=torch.float32)
            real = torch.tensor([ex[i]["eco"] != "synth" for i in idx])
            Y = torch.from_numpy(np.stack([ex[i]["y"] for i in idx]))
            n = len(a)
            is_bad = torch.zeros(len(idx))
            is_bad[:n] = 1
            bce = lambda p, q: F.binary_cross_entropy_with_logits(p, q, reduction="none")  # noqa: E731
            mean = lambda v, m: (v * m).sum() / m.sum().clamp(min=1.0)  # noqa: E731
            # выходы по CVE учатся только на настоящем коде, выходы по приёмам — на учебных ошибках;
            # обычные функции — отрицательные примеры для обоих
            cve, ways = w * real, w * (~real | (is_bad == 0))
            ways[n : 2 * n] *= ~real[n : 2 * n]
            loss = 0.5 * mean(bce(z[:, 0], is_bad), cve)
            loss = loss + 0.7 * mean(bce(z[:, 1 : 1 + K], Y).sum(1), cve) + 1.0 * mean(bce(z[:, 1 + K :], Y).sum(1), ways)
            # уязвимая версия должна получать оценку выше исправленной — по своему классу
            own = Y[:n] > 0
            gap = z[:n] - z[n : 2 * n]
            dc = torch.where(real[:n, None], F.softplus(0.5 - gap[:, 1 : 1 + K]), F.softplus(2.0 - gap[:, 1 + K :])) * own
            loss = loss + 0.5 * mean(dc.sum(1), w[:n])
            # внимание — на строки, которые изменило исправление
            hot = np.zeros((n, x.shape[1]), np.float32)
            for j, i in enumerate(a):
                h = ex[i]["hot"][: x.shape[1]]
                hot[j, : len(h)] = h
            hot = torch.from_numpy(hot)
            part = torch.where(real[:n, None, None], att[:n, :, 1 : 1 + K], att[:n, :, 1 + K :])
            mass = -torch.log((part * hot[:, :, None]).sum(1) + 1e-4) * own * (hot.sum(1, keepdim=True) > 0)
            loss = loss + 0.15 * mean(mass.sum(1), w[:n])
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            run = loss.item() if step == 0 else run * 0.98 + loss.item() * 0.02
            step += 1
            if step % 300 == 0:
                say(f"  дообучение: шаг {step}/{total}, потери {run:.3f}, {time.time() - t1:.0f} с")
        m = evaluate("val")
        say(f"эпоха {ep + 1}: потери {run:.3f}, классы против обычных {np.mean([c['auc_vs_other'] for c in m['classes'].values()]):.3f}, " + ", ".join(f"{k} {v:.3f}" for k, v in m.items() if isinstance(v, float)) + f", {time.time() - t1:.0f} с")
        torch.save(net.state_dict(), dest / "best.pt")

    # ── 3. оценка и выгрузка ──
    m = evaluate("test")
    m["clean"] = evaluate("test", clean=True)
    val_other = [i for i, e in enumerate(ex) if e["s"] == "val" and e["k"] == "other"]
    sv = score(val_other)
    # пороги: какую оценку превышает лишь такая доля обычных функций
    calib = {str(q): [float(x) for x in np.quantile(sv, 1 - q, axis=0)] for q in (0.3, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001)}
    st = [i for i, e in enumerate(ex) if e["s"] == "test"]
    z = score(st)
    bad = np.array([ex[i]["k"] == "bad" for i in st])
    sure = np.array([ex[i]["w"] > 0.7 for i in st])
    usual = np.array([ex[i]["k"] == "other" for i in st])
    way = z[:, 1 + K :].max(1)
    # выходы «известный приём» на чужом настоящем коде: сколько функций помечено при такой уверенности
    m["patterns"] = {str(p): {"cve": float((way[bad & sure] > math.log(p / (1 - p))).mean()), "ordinary": float((way[usual] > math.log(p / (1 - p))).mean())} for p in (0.2, 0.5, 0.9)}
    json.dump({"test": m, "calib": calib}, open(dest / "metrics.json", "w"), indent=1, ensure_ascii=False)
    say(json.dumps(m, indent=1))
    sd = net.state_dict()
    qs = [float(q) for q in calib]
    arr = {k: v.numpy().astype(np.float16) for k, v in sd.items() if not k.startswith(("mlm", "bias"))}
    np.savez_compressed(dest / "weights.npz", dil=np.array(DIL), calib_q=np.array(qs), calib=np.array(list(calib.values()), np.float32), **arr)
    say("готово", (dest / "weights.npz").stat().st_size // 1024, "КБ")


if __name__ == "__main__":
    main()
