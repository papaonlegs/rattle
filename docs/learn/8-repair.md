# 8. Repair a program without weakening its promise

**Needs:** AnTT for the first part. The second part needs [Linux and the Rattle compiler](README.md#the-rattle-compiler) to run, and you can read it without. · **Time:** 15 minutes · **Files:** [`antt/clamp.antt`](antt/clamp.antt), [`rattle/tests/repairs`](../../rattle/tests/repairs)

When code doesn't keep its promise, there are two ways to make the checker say yes. You can repair the code, or you can ask for less. Only the first one is a repair.

`clamp` keeps a number between two limits. This one is broken:

<!-- from: clamp.antt -->
```antt
-- Keep x between low and high.
clamp : ℕ → ℕ → ℕ → ℕ
clamp x low high = cond (ltb x low) high (cond (ltb high x) low x)
```

The file has three promises about it, called `too_low`, `too_high` and `just_right`. The first says: if `low ≤ high` and `x < low`, then `clamp x low high ≡ low`.

`cond test a b` is `a` if the test is true, and `b` if it isn't. `ltb x low` is the test `x < low`. So this reads: if `x < low` then `high`, else if `high < x` then `low`, else `x`. In the folder `docs/learn/antt`:

<!-- run: exit 1 -->
```console
$ antt check clamp.antt
clamp.antt:15:36: NoProofFound: in `too_low`: change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
  The hypotheses hold, and the goal fails, where it asks for `clamp x low high ≡ low`, at `clamp x low high` = `3`, `low` = `2`, `high` = `3`, …
  …
clamp.antt:19:37: NoProofFound: in `too_high`: …
  …
clamp.antt: 2 declaration(s) admitted, 2 rejected, 0 with holes; …
```

The numbers are an example. With `low` = 2, `high` = 3 and `x` = 0 (near the end of the list), `x` is too low, so the answer should be 2. The code gives 3.

## Three repairs that aren't

Each of these makes an error go away:

- **Delete `too_low` and `too_high`.** The rest is accepted, and says nothing about a number outside the limits.
- **Ask for something else.** Change `≡ low` to `≡ high`, so that the promise describes the bug.
- **Ask for the impossible first.** Add `high < low →` to a promise that already has `low ≤ high →`. Now it's about nothing, as in lesson 5.

So keep this rule: **change the code, and leave the promises alone.** If you think that a promise is wrong, say so, and get someone to agree before you change it. That's a decision about what the program is for. The checker can't make it for you.

## The repair

The two results are swapped. A hasty repair fixes only the first:

<!-- edit: clamp.antt -->
```diff
-clamp x low high = cond (ltb x low) high (cond (ltb high x) low x)
+clamp x low high = cond (ltb x low) low (cond (ltb high x) low x)
```

<!-- run: exit 1 -->
```console
$ antt check clamp.antt
clamp.antt:19:37: NoProofFound: in `too_high`: …
  …
clamp.antt: 3 declaration(s) admitted, 1 rejected, 0 with holes; …
```

One promise is still broken. Fix the other result too:

<!-- edit: clamp.antt -->
```diff
-clamp x low high = cond (ltb x low) low (cond (ltb high x) low x)
+clamp x low high = cond (ltb x low) low (cond (ltb high x) high x)
```

<!-- run: exit 0 -->
```console
$ antt check clamp.antt
clamp.antt: 4 declaration(s) admitted, 0 rejected, 0 with holes; …
```

## Repair Rattle programs

This repository has [35 small Rattle programs](../../rattle/tests/repairs/README.md), each with one realistic mistake. They come with a script that judges a repair, and it only takes the body of the function from you. So you can't pass by changing the promise.

Take `last`, which should give back the last item of a list:

<!-- from: rattle/tests/repairs/last/broken.rt -->
```rattle
#[total]
pub fn last(items: &[u32]) -> u32
    requires { 0 < length items.now }
    ensures { item_at items.now (length items.now - 1) ≡ Some result }
{
    items[items.len()]
}
```

`requires` says that the list isn't empty. `items.now` is the list that `items` points to. `item_at` gives `Some` item, or `None` if there's no such place, like `get` in Rust.

In the folder `rattle`, copy the broken program and ask for a verdict. Bazel prints lines of its own first, which we leave out here:

<!-- run: rattle exit 1 -->
```console
$ cp tests/repairs/last/broken.rt my-last.rt
$ python3 tests/repairs/check.py --try my-last.rt last
refused: in_bounds-items, returns
…
    goal in_bounds-items, line 13 : len.result < (length args.items.now)
  …
```

The goal says that the place we read has to be less than the length of the list. The code reads at the length itself, which is one too far, since the first place is 0. Rust would stop the program there. Rattle asks for a proof that it can't happen.

The message ends with advice on how to "answer each goal in proofs/". That's for goals that are true. This one is false, so the code has to change:

<!-- edit: rattle/my-last.rt -->
```diff
-    items[items.len()]
+    items[items.len() - 1]
```

<!-- run: rattle exit 0 -->
```console
$ python3 tests/repairs/check.py --try my-last.rt last
accepted
```

And if you try to change the promise?

<!-- edit: rattle/my-last.rt -->
```diff
-    ensures { item_at items.now (length items.now - 1) ≡ Some result }
+    ensures { 0 ≡ 0 }
```

<!-- run: rattle exit 2 -->
```console
$ python3 tests/repairs/check.py --try my-last.rt last
tampered
Not a repair: it changes something outside the function body.
```

## Your turn

1. **With AnTT:** [`antt/fare.antt`](antt/fare.antt) works out a bus fare. Run `antt check fare.antt`, and find the age in the message. How much should that person pay? Then follow the code for that age, one test at a time. `ltb 65 age` is the test `65 < age`. Repair the line marked `change me`. [One solution](solutions/fare.antt).
2. **With Rattle:** repair [`find`](../../rattle/tests/repairs/find/broken.rt), which looks for a number in a list. Copy it to `my-find.rt`, and judge it with `--try my-find.rt find`. The table of goals in [lesson 7](7-loop.md#try-it-with-rattle) tells you which part of the loop to look at. The invariant is already there, in `tests/repairs/find/proofs/Invariants.antt`. `≢` means "is not equal to". [One solution](solutions/find.rt).

**What you learned:** a repair changes the code and keeps the promise. The checker makes sure of the first part. You, or a script like this one, make sure of the second.

## Where to go from here

- Repair more of [the 35 programs](../../rattle/tests/repairs/README.md).
- Read [the guide to Rattle](../../rattle/docs/GUIDE.md), and [the AnTT primer](../../antt/docs/primer.md) when you need a detail.
- Tell us where you got stuck: [open an issue](https://github.com/rattlelang/rattle/issues). That helps the next reader.
