# 4. Prove something about every list

**Needs:** AnTT · **Time:** 15 minutes · **File:** [`antt/lists.antt`](antt/lists.antt)

There are three traffic lights, so you could check them all. There's no end to the number of lists. How can a proof of a few lines cover all of them? As before, run the commands in `docs/learn/antt`.

## A list

<!-- from: lists.antt -->
```antt
-- A list of numbers is empty, or it is a number put in front of a list.
data List : Type 0 where
  empty : List
  put : ℕ → List → List

-- All of xs, followed by all of ys.
join : List → List → List
join empty ys = ys
join (put x xs) ys = put x (join xs ys)
```

There are two ways to make a list. The list 7, 8 is `put 7 (put 8 empty)`. The name `xs` is said "exes", and is the usual name for "the rest of the list".

`join` calls itself on `xs`, which is one number shorter. So it always reaches `empty` and stops.

## An easy proof and a harder one

<!-- from: lists.antt -->
```antt
-- Joining an empty list in front changes nothing.
empty_first : (ys : List) → join empty ys ≡ ys
unfolding join
empty_first ys = refl

-- Joining an empty list behind changes nothing.
empty_last : (xs : List) → join xs empty ≡ xs
unfolding join
empty_last empty = refl
empty_last (put x xs) = ap (put x) (empty_last xs)
```

The first is just the first line of `join`, so `refl` proves it.

The second is different, since `join` takes its first list apart, and here that could be any list. There are two cases.

Remember from lesson 3 that `ap` does the same thing to both sides.

- **The list is empty.** Then `join empty empty` is `empty`, and `refl` proves it.
- **The list is `put x xs`.** Then `join (put x xs) empty` is `put x (join xs empty)`. We'd be done if we knew that `join xs empty` is `xs`. But that's the statement that we're proving, for a shorter list. So the proof calls itself: `empty_last xs` proves `join xs empty ≡ xs`. Then `ap (put x)` puts `x` in front on both sides.

This is called **induction**. It works for the same reason that `join` works: each call is about a shorter list, so it ends at `empty`. For the list 7, 8, the proof for `empty` gives the one for 8, which gives the one for 7, 8.

If you've written a recursive function, you've done this before. Here, the function returns a proof.

<!-- run: exit 0 -->
```console
$ antt check lists.antt
lists.antt: 4 declaration(s) admitted, 0 rejected, 0 with holes; …
```

## See what the proof needs

Put a hole in the second case:

<!-- edit: lists.antt -->
```diff
-empty_last (put x xs) = ap (put x) (empty_last xs)
+empty_last (put x xs) = ?
```

<!-- run: exit 1 -->
```console
$ antt check lists.antt
…
lists.antt:26:25: goal ? in `empty_last`
    x : ℕ
    xs : List
    unfolding join
  ⊢ join (put x xs) empty ≡ put x xs  (computed: put x (join xs empty) ≡ put x xs)
lists.antt: 3 declaration(s) admitted, 0 rejected, 1 with holes; …
```

`(computed: …)` is the same goal after the checker has worked out what it can. It's often the easier one to read. Both sides start with `put x`, and what differs is `join xs empty` and `xs`. So you need `ap (put x)`, and a proof about `xs`.

## A proof that goes in circles

What if the proof calls itself on the same list?

<!-- edit: lists.antt -->
```diff
-empty_last (put x xs) = ?
+empty_last (put x xs) = empty_last (put x xs)
```

<!-- run: exit 1 -->
```console
$ antt check lists.antt
…
lists.antt:26:25: NotStructural: in `empty_last`: write the pattern's own variable at the argument that gets smaller; …
  …
lists.antt: 3 declaration(s) admitted, 1 rejected, 0 with holes; …
```

`NotStructural` means that a function calls itself on something that isn't smaller. As a program, this would run forever. As a proof, it says "this is true because it's true", which would let you prove anything. The checker refuses it. Put the original line back before you go on.

## Your turn

[`antt/lists_exercise.antt`](antt/lists_exercise.antt) has two exercises. In each one, the first case doesn't need induction, and the second case does.

1. `join_twice`: it doesn't matter which two of three lists you join first. This is very close to `empty_last`. The proof calls itself on the shorter list `xs`, and passes the other two along: `join_twice xs ys zs`.
2. `join_size`: joining loses no numbers. The file defines `size`, which counts the numbers in a list. This one is about whole numbers, so use `omega` from lesson 1, which looks for proofs in arithmetic. It's enough by itself for the first case. For the second, hand it the same statement about the shorter list, in round brackets: `omega (join_size xs ys)`.

Check your work with `antt check lists_exercise.antt`. [One solution](solutions/lists_exercise.antt).

**What you learned:** to prove something about every list, prove it for the empty list, and prove it for a longer list using the proof for a shorter one.

Next: [5. What a yes doesn't tell you](5-what-yes-means.md)
