# 7. A loop, and what stays true

**Needs:** AnTT for the first part. The second part needs [Linux and the Rattle compiler](README.md#the-rattle-compiler) to run, and you can read it without. · **Time:** 15 minutes · **Files:** [`antt/times.antt`](antt/times.antt), [`rattle/tests/learn/times`](../../rattle/tests/learn/times)

This function multiplies by adding again and again:

<!-- from: rattle/tests/learn/times/src/lib.rt -->
```rattle
#[total]
pub fn times(x: u8, y: u8) -> u32
    ensures { result ≡ x * y }
{
    let mut total = 0;
    let mut i = 0;
    while i < y {
        total += x as u32;
        i += 1;
    }
    total
}
```

How do you know that `total` is right at the end? You could follow it for `x` = 4 and `y` = 3:

| When we look | `i` | `total` |
|---|---|---|
| Before the loop | 0 | 0 |
| After round 1 | 1 | 4 |
| After round 2 | 2 | 8 |
| After round 3 | 3 | 12 |

Both numbers change all the time. But one thing is true in every row: `total` is `x * i`. Something that's true each time the loop comes round is called an **invariant**, since it doesn't vary.

At the end, `i` is `y`. So `total` is `x * y`, and we're done.

To use an invariant, you check three things:

1. **Start:** it's true before the first round.
2. **Step:** if it's true before a round, it's true after it.
3. **End:** when the loop stops, it gives you what you promised.

If that sounds like the induction in lesson 4, it is. "Start" is the empty list, and "step" is the longer one.

## Try it with AnTT

AnTT has no loops, so [`antt/times.antt`](antt/times.antt) writes this one as a function that calls itself. It counts the rounds that are left, and takes the total so far.

<!-- from: times.antt -->
```antt
-- The loop with some rounds left to go. Each round adds x to the total.
loop : ℕ → ℕ → ℕ → ℕ
loop x zero total = total
loop x (suc rounds) total = loop x rounds (total + x)
```

`suc rounds` means "one more than `rounds`". So the last line is for when at least one round is left. The file then defines `times x y` as `loop x y 0`, and has two proofs. This is the statement of the first:

<!-- from: times.antt -->
```antt
-- The invariant: what the loop adds, whatever the total is when we look.
loop_adds : (x rounds total : ℕ) → loop x rounds total ≡ total + x * rounds
```

The second uses it to prove the promise, `times x y ≡ x * y`. In the folder `docs/learn/antt`:

<!-- run: exit 0 -->
```console
$ antt check times.antt
times.antt: 4 declaration(s) admitted, 0 rejected, 0 with holes; …
```

**A common mistake** is an invariant that says too little. The loop starts with a total of 0, so why not only talk about that? Add this to the end of the file:

<!-- add: times.antt -->
```antt

from_zero : (x rounds : ℕ) → loop x rounds 0 ≡ x * rounds
unfolding loop
from_zero x zero = omega
from_zero x (suc rounds) = omega (from_zero x rounds)
```

<!-- run: exit 1 -->
```console
$ antt check times.antt
times.antt:28:28: TacticRefused: in `from_zero`: `omega`: the goal does not follow from what it read. …
  …
times.antt: 4 declaration(s) admitted, 1 rejected, 0 with holes; …
```

The statement is true, but this proof doesn't work. The message names numbers here too, and then says that they "may be no real counterexample". They aren't one. After one round the total is `x`, and `from_zero x rounds` only knows about a total of 0. That doesn't help in the middle of the loop. `loop_adds` is about any total, so it does help. Take the lines out again if you like.

**A stronger statement can be easier to prove**, since you also have more to use in the step.

## Try it with Rattle

For a Rattle loop, you write the invariant in [`proofs/Invariants.antt`](../../rattle/tests/learn/times/proofs/Invariants.antt). The compiler makes the goals.

<!-- from: rattle/tests/learn/times/proofs/Invariants.antt -->
```antt
times = record {
  loop-i = λ now. (now.i ≤ now.y) × (now.total ≡ now.x * now.i);
  loop-i-measure = λ now. now.y - now.i;
}
```

- **`loop-i`** is the invariant. `λ now.` is a function with one input, like `|now|` in Rust, and `now` holds the variables at the moment that we look. `×` means "and". So it says: `i` is at most `y`, and `total` is `x` times `i`.
- **`loop-i-measure`** is a number that gets smaller each round. A whole number can't get smaller forever, so the loop has to stop. `#[total]` needs this.

In the folder `rattle`:

<!-- run: rattle exit 0 -->
```console
$ bazel build //tests/learn/times
```

Now make the loop start at 1 instead of 0, in `tests/learn/times/src/lib.rt`:

<!-- edit: rattle/tests/learn/times/src/lib.rt -->
```diff
-    let mut i = 0;
+    let mut i = 1;
```

<!-- run: rattle exit 1 -->
```console
$ bazel build //tests/learn/times
…
error: `times` has goals that its tactic doesn't prove
  …
    goal loop-i-init, line 12 : times.loop-i { … total = 0; i = 1; … }
  …
```

The name of the goal tells you which of the three checks failed:

| Goal | Check |
|---|---|
| `loop-i-init` | **Start.** The invariant isn't true before the first round. |
| `loop-i-preserved` | **Step.** A round breaks it. |
| `returns` | **End.** It's too weak to give you the promise. |
| `loop-i-smaller` | The measure doesn't get smaller, so the loop might not stop. |
| `overflow_add-total` | `total` might get too large for a `u32`. A loop with too weak an invariant often shows this too, since nothing says how large `total` can be. |

The full message is long, so look for the lines that start with `goal`. Here it's the start: `i` is 1 and `total` is 0, but the invariant says that `total` is `x * 1`. Put the line back.

## Your turn

1. **With AnTT:** in [`antt/savings.antt`](antt/savings.antt), 5 coins go into a jar each day and 2 come out, so it gains 3. The proofs are there, but the invariant `jar_holds` isn't finished. If the jar holds `coins` now, what does it hold after `days` more days? Replace the `?` with a formula that uses `coins` and `days`. (Until you do, the check says `CannotInfer`.) Run `antt check savings.antt`. [One solution](solutions/savings.antt).
2. **With Rattle:** [`exercise.rt`](../../rattle/tests/learn/times/exercise.rt) has the same function, but it counts down. In `tests/learn/times`, copy it over `src/lib.rt`, and copy `exercise-invariants.antt` over `proofs/Invariants.antt`. Then finish the invariant on the line marked `change me`. It's called `loop-left` now, because the loop counts with `left`. Join a second part to it with `×`, on the same line. What do `now.total`, `now.left`, `now.x` and `now.y` have to do with each other in every round? Make a table like the one above. [One solution](solutions/times-invariants.antt).

**What you learned:** to prove something about a loop, say what's true in every round. It has to be true at the start, each round has to keep it true, and it has to be strong enough at the end.

Next: [8. Repair a program without weakening its promise](8-repair.md)
