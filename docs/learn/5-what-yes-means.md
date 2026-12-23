# 5. What a yes doesn't tell you

**Needs:** AnTT · **Time:** 15 minutes · **Files:** [`antt/yes.antt`](antt/yes.antt), [`antt/empty.antt`](antt/empty.antt)

The checker says yes. What do you know now? You know that the statement follows from what was assumed. You don't know that it's the statement you wanted.

This lesson has four ways to be let down. It matters most when someone else wrote the proof, or an AI agent did. You don't need to read the proof. You do need to read the promise. As before, run the commands in `docs/learn/antt`.

## 1. The proof isn't finished

You've seen this one. A `?` counts as a hole, and `antt check` refuses the file. So a gap can't hide, as long as you look at the result of the check and not at what someone says about it.

## 2. Something was assumed

An **axiom** is a statement that's taken as true without a proof. This one is false:

<!-- from: yes.antt -->
```antt
axiom trust_me : (n : ℕ) → n ≡ n + 1

borrowed : (n : ℕ) → n ≡ n + 1
borrowed n = trust_me n
```

<!-- run: exit 1 -->
```console
$ antt check yes.antt
yes.antt: 1 declaration(s) admitted, 0 rejected, 0 with holes, 1 axiom; …
yes.antt: what was checked declares or rests on 1 axiom, which nothing proves:
yes.antt: axiom: learn.yes.trust_me
yes.antt:8:7: AxiomNotAccepted: this check does not accept the axiom `learn.yes.trust_me`, on which `borrowed` rests. …
```

The checker refuses an axiom unless you allow it by name. If you do, it says yes:

<!-- run: exit 0 -->
```console
$ antt check --allow-axioms learn.yes.trust_me yes.antt
yes.antt: 1 declaration(s) admitted, 0 rejected, 0 with holes, 1 axiom; …
yes.antt: what was checked declares or rests on 1 axiom, which nothing proves:
yes.antt: axiom: learn.yes.trust_me
```

`borrowed` was accepted, and it's nonsense. From one false axiom you can prove anything. A project can also allow axioms in the file `antt-project.json` in its top folder, under `"axioms"`. Ours has none. Either way, the check prints the list, so read it. If no list is printed, there are no axioms.

## 3. The promise is about nothing

Look at this code. It's meant to leave a volume alone if it's between 5 and 10. It always gives back 0.

<!-- from: empty.antt -->
```antt
-- Keep a volume between 5 and 10 as it is.
keep : ℕ → ℕ
keep n = 0

-- The promise: if n is between 5 and 10, keep n is n.
keeps_it : (n : ℕ) → 10 ≤ n → n ≤ 5 → keep n ≡ n
unfolding keep
keeps_it n low high = omega
```

<!-- run: exit 0 -->
```console
$ antt check empty.antt
empty.antt: 2 declaration(s) admitted, 0 rejected, 0 with holes; …
```

Accepted, without a warning. Read the promise again. It says: if `n` is **at least 10** and **at most 5**, then `keep n` is `n`. The limits are swapped. No number is like that, so the promise is about nothing, and it's true of any code. People call such a promise **vacuous**, which means empty.

**To catch this, use the promise once.** Pick an ordinary input, such as 7, and see if the promise applies to it. Add these lines at the end of the file:

<!-- add: empty.antt -->
```antt

one_use : keep 7 ≡ 7
one_use = keeps_it 7 omega omega
```

`keeps_it` needs a number and two proofs: that the number is at least 10, and that it's at most 5. We ask `omega` for both.

<!-- run: exit 1 -->
```console
$ antt check empty.antt
empty.antt:17:22: TacticRefused: in `one_use`: `omega`: the goal does not follow from what it read. All of that holds, and the goal fails: it has no unknown, and computes to `10 ≤ 7`. …
  …
empty.antt: 2 declaration(s) admitted, 1 rejected, 0 with holes; …
```

`10 ≤ 7` is false, so the promise doesn't cover 7. Now correct the promise:

<!-- edit: empty.antt -->
```diff
-keeps_it : (n : ℕ) → 10 ≤ n → n ≤ 5 → keep n ≡ n
+keeps_it : (n : ℕ) → 5 ≤ n → n ≤ 10 → keep n ≡ n
```

<!-- run: exit 1 -->
```console
$ antt check empty.antt
empty.antt:14:23: TacticRefused: in `keeps_it`: `omega`: the goal does not follow from what it read. All of that holds, and the goal fails, at `n` = …
  …
```

The promise is about something now, and the checker refuses the code, as it should. (It also says that it didn't check `one_use`, which depends on `keeps_it`. One failure can cause others, so start with the first.) Change `keep n = 0` to `keep n = n`, and everything is accepted:

<!-- edit: empty.antt -->
```diff
-keep n = 0
+keep n = n
```

<!-- run: exit 0 -->
```console
$ antt check empty.antt
empty.antt: 3 declaration(s) admitted, 0 rejected, 0 with holes; …
```

## 4. The promise is too weak

A promise can be true, and about something, and still not say enough. Take a function that sorts a list. "The result is in order" sounds right. But a function that always gives back an empty list keeps that promise, since an empty list is in order. You also need "the result has the same items".

**To catch this, try to cheat.** Think of code that's clearly wrong, and ask if it keeps the promise. You'll do that in the exercise.

## Your turn

In lesson 1 you repaired the sharing of coins, with the promise that no coin is lost. [`antt/fair.antt`](antt/fair.antt) keeps that promise too: the first two people get nothing, and the third gets everything.

1. Run `antt check fair.antt`. The messages are all about `fair`, which isn't finished. (`⊢ Type ?ℓ0` means that a statement has to go there.) There's none about `nothing_lost`, so the unfair code keeps that promise.
2. `fair` needs a statement. Replace its `?` so that it says: the third person gets at most 2 coins more than the first. Write it with `≤` and `+`.
3. Check again. The unfair code is now refused.
4. Repair the three lines marked `change me` until both promises hold. The file already brings in `/` and `%`.
5. Now try to cheat again. Can you think of unfair code that keeps both promises? Try it in the same file.

[One solution](solutions/fair.antt) for steps 1 to 4.

<details>
<summary>An answer to step 5</summary>

Yes. Give everything to the second person. The first and the third get nothing, so the third doesn't get more than the first, and no coin is lost. The promise says nothing about the second person. To rule this out, you'd compare every person with every other.

</details>

## A checklist

When you're given a proof that you didn't write, ask:

- [ ] Did I run the check myself, with `--no-cache`, and did it end with `0 rejected, 0 with holes`?
- [ ] Does it list any axioms? Do I believe each one?
- [ ] For each promise: what does it need first, and does that fit an ordinary input?
- [ ] Could I write bad code that keeps this promise?
- [ ] Was the promise changed along with the code? Compare the two versions.

Even then, you trust the checker itself. AnTT is new, and it has [known problems](../../antt/docs/overview.md). For a Rattle program you also trust [a few more parts](../../rattle/docs/THREAT_MODEL.md), such as the step that reads your source code. A proof doesn't say how fast a program is, or that nobody wanted something else.

**What you learned:** the checker makes sure that the code keeps the promise. You make sure that it's the right promise.

You've finished the lessons that only need AnTT. The next three are about Rattle, and each has a part that you can do with AnTT alone.

Next: [6. A Rattle function with a contract](6-contract.md)
