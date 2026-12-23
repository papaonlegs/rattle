# 6. A Rattle function with a contract

**Needs:** AnTT for the first part. The second part needs [Linux and the Rattle compiler](README.md#the-rattle-compiler) to run, and you can read it without. · **Time:** 10 minutes · **Files:** [`antt/max.antt`](antt/max.antt), [`rattle/tests/learn/max`](../../rattle/tests/learn/max)

Rattle looks like Rust. What's new is that a function can carry its promises, and that they're checked when you build it. Together, a function's promises are called its **contract**.

<!-- from: rattle/tests/learn/max/src/lib.rt -->
```rattle
#[total]
pub fn max(x: u8, y: u8) -> u8
    ensures left { x ≤ result }
    ensures right { y ≤ result }
    ensures one { (result ≡ x) ⊎ (result ≡ y) }
{
    if x < y { y } else { x }
}
```

- **`ensures`** is a promise about what the function gives back, which is called `result`. A name like `left` is optional. It tells you which promise failed.
- **Between the braces** is AnTT, the language of the last five lessons. There, `x` stands for the number in the `u8`, a whole number like those in the last lessons. `⊎` means "or".
- **`x < y`** and the rest of the body is ordinary code.
- **`#[total]`** is one more promise: the function always comes back with an answer. It doesn't crash or run forever.

A contract can also have a **`requires`** line. It says what must be true before the call, and whoever calls the function has to prove it. `max` works for all inputs, so it has none.

Why three promises? The first two say that the result is at least as large as both inputs. Is that enough? A function that always gives back 255 would pass, since no `u8` is larger. The third promise rules that out: the result must be one of the two inputs.

## Try it with AnTT

[`antt/max.antt`](antt/max.antt) has the same function and the same three promises, written in AnTT. This checks the idea. It doesn't check the Rattle code, which is what the compiler is for.

<!-- from: max.antt -->
```antt
-- cond test a b is  if test { a } else { b },  and  ltb x y  is the test x < y.
max : ℕ → ℕ → ℕ
max x y = cond (ltb x y) y x
```

In the folder `docs/learn/antt`:

<!-- run: exit 0 -->
```console
$ antt check max.antt
max.antt: 4 declaration(s) admitted, 0 rejected, 0 with holes; …
```

Now swap the two results:

<!-- edit: max.antt -->
```diff
-max x y = cond (ltb x y) y x
+max x y = cond (ltb x y) x y
```

<!-- run: exit 1 -->
```console
$ antt check max.antt
max.antt:16:12: NoProofFound: in `left`: change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
  The hypotheses hold, and the goal fails, where it asks for `x ≤ max x y`, at `max x y` = `0`, `x` = `1`, … `y` = `0`
  …
max.antt:20:13: NoProofFound: in `right`: …
  …
max.antt: 2 declaration(s) admitted, 2 rejected, 0 with holes; …
```

`grind_qf` is a tactic, a helper that looks for proofs, like `omega`. It can also follow an `if`. It gives you an example: for `x` = 1 and `y` = 0, the code gives 0, and 1 isn't at most 0. The message starts with "change the statement". That's one way out, but here the statement is right and the code is wrong.

`one` is still accepted. The broken code does give back one of its inputs, just not the larger one. Put the line back before you go on.

**Do you have Linux and the compiler?** Go on. On a Mac, or without the compiler, read the next part without running it, and then do the first exercise.

## Try it with Rattle

In the folder `rattle`:

<!-- run: rattle exit 0 -->
```console
$ bazel build //tests/learn/max
```

Bazel is the build tool. If the build succeeds, the contract is proved. There's no message about the proof. You didn't write a proof, because the file [`proofs/Lib.antt`](../../rattle/tests/learn/max/proofs/Lib.antt) tells the compiler to try a tactic on every goal. That's enough for all the functions in this course.

Now reverse the comparison in `tests/learn/max/src/lib.rt`:

<!-- edit: rattle/tests/learn/max/src/lib.rt -->
```diff
-    if x < y { y } else { x }
+    if x > y { y } else { x }
```

<!-- run: rattle exit 1 -->
```console
$ bazel build //tests/learn/max
…
error: `max` has goals that its tactic doesn't prove
 --> tests/learn/max/src/lib.rt:7:1
  …
    goal returns-clause-left, line 12 : ⟦x ≤ result⟧ where x = args.x, result = if-x-y.value
      …
      -- The hypotheses hold, and the goal fails, where it asks for … at `known.args.x`
      -- = `1`, `known.if-x-y.value` = `0`, `known.args.y` = `0`
    goal returns-clause-right, line 12 : ⟦y ≤ result⟧ where y = args.y, result = if-x-y.value
      …
    if a goal is false, fix the code, its contract or an invariant
  …
```

It's long, but you know how to read it. Look for the lines that start with `goal`:

- `returns-clause-left` is the promise `left`, at the point where the function returns.
- Between `⟦` and `⟧` is the promise, as you wrote it.
- `args.x` and `known.args.x` both mean the input `x`, and `if-x-y` is the `if` in the code.
- The numbers are an example that breaks it: `x` is 1, `y` is 0, and the value of the `if` is 0.

Further down, the message shows how to write a proof yourself. That's for a goal that's true. This one is false, so follow the line "if a goal is false, fix the code".

Put the line back before you go on.

## What happens if you skip the proof?

`rattle build --unproved` skips every proof, so that you can try things out quickly. Be careful with it in Rattle, because the proofs do the work of checks that you may expect while the program runs.

In a `.rt` file, reading `v[i]` has a `requires`: `i` has to be a place in `v`. Once that's proved, there's nothing left to check, so the program doesn't check. If you skip the proof, `v[3]` of a list with three entries can give you whatever lies in memory after it, with no error. We tried it and got 0.

A file that ends in `.rs` follows Rust's rules. There the program checks, and stops with `index out of bounds`.

## Your turn

1. **With AnTT:** [`antt/min.antt`](antt/min.antt) promises the smaller of two numbers, but its code always gives back `x`. Repair the line marked `change me` with `cond` and `ltb`, as in `max`, and run `antt check min.antt`. [One solution](solutions/min.antt).
2. **With Rattle:** copy [`exercise.rt`](../../rattle/tests/learn/max/exercise.rt) over `src/lib.rt` in the same folder. It replaces `max` with a function `min`. Write its body, and build `//tests/learn/max` again. [One solution](solutions/max.rt).

**What you learned:** a contract is a list of promises next to the code. When you build the code, the promises are checked, and a failure names the promise and often an input.

Next: [7. A loop, and what stays true](7-loop.md)
