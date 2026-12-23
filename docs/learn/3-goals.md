# 3. Read goals and errors

**Needs:** AnTT · **Time:** 15 minutes · **File:** [`antt/goals.antt`](antt/goals.antt)

You don't have to know a whole proof before you start. You can leave a gap, and the checker tells you what belongs there. This is how most proofs get written. As before, run the commands in `docs/learn/antt`.

## Ask with a question mark

`goals.antt` has the traffic light again, with a function `before` that goes back one step. It has a proof that going forward and then back changes nothing:

<!-- from: goals.antt -->
```antt
back_again : (l : Light) → before (next l) ≡ l
```

And it has a statement without a proof:

<!-- from: goals.antt -->
```antt
-- If a is the light after b, then b is the light before a.
undo : (a b : Light) → a ≡ next b → before a ≡ b
undo a b p = ?
```

An `→` between two statements means "if … then". So this reads: for all lights `a` and `b`, if `a` equals `next b`, then `before a` equals `b`.

The proof is a function with three inputs: the two lights, and `p`, which is a proof of `a ≡ next b`. A proof that you're given like this is called a **hypothesis**. You may use it, and you don't have to prove it.

The `?` is a **hole**, a gap to fill in later.

<!-- run: exit 1 -->
```console
$ antt check goals.antt
goals.antt:28:14: goal ? in `undo`
    a : Light
    b : Light
    p : a ≡ next b
  ⊢ before a ≡ b
goals.antt: 4 declaration(s) admitted, 0 rejected, 1 with holes; …
```

This isn't an error message. It's the state of your proof:

- **Above the `⊢`** is what you have: two lights, and the fact `p`.
- **After the `⊢`** is the **goal**, which is what you still have to prove. You can read `⊢` as "so show that".

## Two tools for equalities

| You have | You write | You get |
|---|---|---|
| `p : x ≡ y` | `ap f p` | `f x ≡ f y`: do the same thing to both sides |
| `p : x ≡ y` and `q : y ≡ z` | `p ∙ q` | `x ≡ z`: join two steps, if the end of the first is the start of the second |

`ap` is short for "apply". To type `∙`, copy it from here. It isn't a full stop. Both tools come from AnTT's library, and the file brings them in with its first `from … use …` line.

You can also read the first row backwards: **if the goal is `f x ≡ f y`, try `ap f ?`**. What's left to prove is `x ≡ y`.

Our goal is about `before a`, and `p` is about `a`. So do `before` to both sides of `p`:

<!-- edit: goals.antt -->
```diff
-undo a b p = ?
+undo a b p = ap before p
```

<!-- run: exit 1 -->
```console
$ antt check goals.antt
goals.antt:28:14: TypeMismatch: in `undo`: expected type `before a ≡ b`, but this has type `before a ≡ before (next b)`
  …
goals.antt: 4 declaration(s) admitted, 1 rejected, 0 with holes; …
```

You'll see more lines. They're advice about `unfolding` and warnings about unused names, and you can ignore them here. Compare the two types:

    expected   before a ≡ b
    this has   before a ≡ before (next b)

The left sides agree. The right sides don't, so we aren't there yet. We need one more step, from `before (next b)` to `b`. Add a step, and leave a hole for it:

<!-- edit: goals.antt -->
```diff
-undo a b p = ap before p
+undo a b p = ap before p ∙ ?
```

<!-- run: exit 1 -->
```console
$ antt check goals.antt
goals.antt:28:28: goal ? in `undo`
    a : Light
    b : Light
    p : a ≡ next b
  ⊢ before (next b) ≡ b
goals.antt: 4 declaration(s) admitted, 0 rejected, 1 with holes; …
```

The goal is smaller now, and we've seen it before. `back_again` says `before (next l) ≡ l` for every light `l`. A proof is a function, so give it the light `b` by writing `back_again b`:

<!-- edit: goals.antt -->
```diff
-undo a b p = ap before p ∙ ?
+undo a b p = ap before p ∙ back_again b
```

<!-- run: exit 0 -->
```console
$ antt check goals.antt
goals.antt: 5 declaration(s) admitted, 0 rejected, 0 with holes; …
```

## When you're stuck

1. Read only the first line of the first error. The rest is often advice.
2. For a `TypeMismatch`, write "expected" and "has" under each other, and find the first difference.
3. Replace the part that you're not sure about with `?` and look at its goal.
4. Ask whether the goal is true at all. If you can think of a case where it's false, no proof exists. Change the code or the statement.

## Your turn

[`antt/goals_exercise.antt`](antt/goals_exercise.antt) has three holes. You need one more tool: if `p` proves `x ≡ y`, then `sym p` proves `y ≡ x`.

1. `same_next` needs one tool.
2. `other_way` needs two, one inside the other. Use brackets: `ap f (sym p)`.
3. `through` joins two steps with `∙`. Write `p ∙ ?` first, and read the new goal. Both of its sides start with the same function, so the advice under the table fits: try `ap f ?`.

Check your work with `antt check goals_exercise.antt`. [One solution](solutions/goals_exercise.antt).

**What you learned:** put a `?` where you don't know, read what you have and what you need, and make the goal smaller one step at a time.

Next: [4. Prove something about every list](4-induction.md)
