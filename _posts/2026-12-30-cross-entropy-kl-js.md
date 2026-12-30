---
layout: post
title: "Cross-Entropy, KL Divergence, and Jensen–Shannon Divergence"
date: 2026-12-30
description: "How cross-entropy, forward and reverse KL, and Jensen–Shannon divergence compare—with consistent notation and one numerical example."
tags: ml information-theory loss-functions distillation
comments: true
---

Cross-entropy, KL divergence, and Jensen–Shannon divergence all compare probability distributions. Their formulas look similar, but they answer different questions: how surprising are the targets under a model, how much do two distributions disagree in a chosen direction, and how different are they under a symmetric comparison?

This post uses the same notation throughout and works through one example. For how these objectives enter model training, see [QAD, OPD, MOPD, and RLVR]({{ '/blog/2026/qad-opd-mopd-rlvr/' | relative_url }}).

## Notation and units

Let $$q(v)$$ be a target distribution and $$p(v)$$ a model's prediction over the same discrete outcomes $$v$$. Both distributions sum to one. In language-model distillation, $$q$$ can be a frozen teacher and $$p$$ a student, evaluated at the same fixed prompt and response prefix.

All formulas here use natural logarithms and are measured in **nats**. Using base-2 logarithms gives **bits**. Divide a value in nats by $$\ln 2$$ to convert it to bits.

The terms *forward* and *reverse* KL depend on the chosen reference convention. Here, **forward means target-to-model**, $$D_{\mathrm{KL}}(q\|p)$$, and **reverse means model-to-target**, $$D_{\mathrm{KL}}(p\|q)$$. Writing the arguments explicitly avoids ambiguity.

## 1. Entropy: the target's own uncertainty

Entropy measures uncertainty within one distribution:

$$
H(q)=-\sum_v q(v)\ln q(v).
$$

A target that always selects the same outcome has zero entropy. A target that spreads probability across several outcomes has positive entropy. This gives us the baseline needed to understand cross-entropy.

## 2. Cross-entropy: score the model on target outcomes

Cross-entropy averages the model's negative log probability using the target distribution:

$$
\boxed{H(q,p)=-\sum_v q(v)\ln p(v)
=\mathbb{E}_{v\sim q}[-\ln p(v)].}
$$

The target supplies the weights $$q(v)$$; the model supplies the probabilities inside the logarithm. Assigning a low probability to an outcome that the target considers likely incurs a large penalty.

### A single correct label

If the target is one-hot at the correct token $$y^*$$, only one term remains:

$$
L_{\mathrm{CE}}=-\ln p(y^*).
$$

For a target of **Paris** and a model probability of $$0.40$$:

$$
L_{\mathrm{CE}}=-\ln(0.40)\approx0.9163.
$$

This is the familiar negative log-likelihood loss for a correct class or token. Cross-entropy also supports **soft targets**, such as a teacher distribution that assigns nonzero probability to multiple tokens.

### Does cross-entropy become zero when the distributions match?

Generally, it does not. When $$p=q$$:

$$
H(q,p)=H(q).
$$

Even a perfect match retains the target's own uncertainty. The zero-loss case for a one-hot target is a special case because that target has zero entropy.

## 3. Forward KL: mismatch beyond the target's entropy

Forward KL compares the target directly with the model:

$$
\boxed{D_{\mathrm{KL}}(q\|p)=\sum_v q(v)\ln\frac{q(v)}{p(v)}.}
$$

Expanding the log-ratio gives:

$$
\begin{aligned}
D_{\mathrm{KL}}(q\|p)
&=\sum_v q(v)\ln q(v)-\sum_v q(v)\ln p(v) \\[4pt]
&=H(q,p)-H(q).
\end{aligned}
$$

Thus, **cross-entropy equals target entropy plus forward KL**:

$$
\boxed{H(q,p)=H(q)+D_{\mathrm{KL}}(q\|p).}
$$

KL removes the baseline uncertainty and measures the remaining mismatch. It is nonnegative and is zero when the distributions match.

### Why teacher cross-entropy and forward KL give the same gradients

When $$q$$ is frozen, its entropy does not depend on the student's parameters $$\theta$$:

$$
\nabla_\theta H(q,p_\theta)
=\nabla_\theta D_{\mathrm{KL}}(q\|p_\theta).
$$

The two scalar loss values differ, but they produce the same student gradients for the same fixed target distribution. This is why a distillation implementation can use soft-target cross-entropy to optimize a forward-KL objective.

## 4. Reverse KL: change the weighting distribution

Swapping the arguments gives reverse KL:

$$
\boxed{D_{\mathrm{KL}}(p\|q)=\sum_v p(v)\ln\frac{p(v)}{q(v)}.}
$$

The expectation is now under the **model**. Forward KL emphasizes outcomes according to the target's probabilities; reverse KL emphasizes outcomes according to the model's probabilities.

These are different objectives. In general:

$$
D_{\mathrm{KL}}(q\|p)\ne D_{\mathrm{KL}}(p\|q).
$$

Reverse KL can also be written as a cross-entropy minus an entropy:

$$
D_{\mathrm{KL}}(p\|q)=H(p,q)-H(p).
$$

However, when the model $$p_\theta$$ is being trained, **its entropy changes too**. We cannot drop $$H(p_\theta)$$ as a constant the way we dropped the frozen target's entropy for forward KL.

## 5. Jensen–Shannon: compare both distributions with their mixture

For the usual equal-weight Jensen–Shannon divergence, first form the midpoint distribution:

$$
m(v)=\frac{p(v)+q(v)}{2}.
$$

Then compare each distribution with that same mixture:

$$
\boxed{\operatorname{JS}(p,q)
=\frac12D_{\mathrm{KL}}(p\|m)
+\frac12D_{\mathrm{KL}}(q\|m).}
$$

Equivalently:

$$
\operatorname{JS}(p,q)
=H(m)-\frac12H(p)-\frac12H(q).
$$

Unlike an individual KL direction, JS is **symmetric**: exchanging $$p$$ and $$q$$ leaves the result unchanged. With natural logarithms:

$$
0\le\operatorname{JS}(p,q)\le\ln2\approx0.6931.
$$

The mixture gives positive probability wherever either input distribution does, so JS remains finite even when their supports do not overlap. For example, if one distribution puts all probability on Paris and the other puts all probability on Lyon, their JS divergence is $$\ln2$$, while both direct KL directions are infinite.

### Is JS forward KL plus reverse KL?

No. In JS, both KL terms point toward the **mixture** $$m$$. Adding the two direct KL directions instead gives **Jeffreys divergence**:

$$
J(p,q)=D_{\mathrm{KL}}(p\|q)+D_{\mathrm{KL}}(q\|p).
$$

Jeffreys divergence is also symmetric, but it can be unbounded. It is a different quantity from JS.

### Divergence versus distance

The **Jensen–Shannon distance** is the square root of JS divergence. This matters in code: [SciPy's `jensenshannon`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.jensenshannon.html) returns the **distance**, so its result must be squared to obtain the divergence for the same logarithm base.

## One numerical example

Use two possible answers at a fixed prefix:

| Outcome | Target $$q$$ | Model $$p$$ | Mixture $$m$$ |
| --- | --- | --- | --- |
| Paris | 0.80 | 0.40 | 0.60 |
| Lyon | 0.20 | 0.60 | 0.40 |

Cross-entropy scores the model using target weights:

$$
H(q,p)=-0.8\ln(0.4)-0.2\ln(0.6)\approx0.8352.
$$

Subtracting the target entropy gives forward KL:

$$
D_{\mathrm{KL}}(q\|p)\approx0.8352-0.5004=0.3348.
$$

Changing the weights and reversing the ratio gives reverse KL:

$$
D_{\mathrm{KL}}(p\|q)
=0.4\ln\frac{0.4}{0.8}+0.6\ln\frac{0.6}{0.2}
\approx0.3819.
$$

For JS, both distributions are compared with $$m=(0.6,0.4)$$:

$$
\begin{aligned}
\operatorname{JS}(p,q)
&=\frac12D_{\mathrm{KL}}\bigl((0.4,0.6)\|(0.6,0.4)\bigr) \\[4pt]
&\quad+\frac12D_{\mathrm{KL}}\bigl((0.8,0.2)\|(0.6,0.4)\bigr) \\[4pt]
&\approx0.0863.
\end{aligned}
$$

| Quantity | Value in nats |
| --- | ---: |
| Target entropy $$H(q)$$ | 0.5004 |
| Cross-entropy $$H(q,p)$$ | 0.8352 |
| Forward KL | 0.3348 |
| Reverse KL | 0.3819 |
| JS divergence | 0.0863 |
| Jeffreys divergence | 0.7167 |

The smaller numerical value of JS does not establish that it is a better training objective. Its definition and scale differ from those of the other quantities.

## Comparison

<div class="table-responsive" markdown="1">

| Quantity | Comparison | Symmetric? | Value when model matches target | Upper bound |
| --- | --- | --- | --- | --- |
| Cross-entropy | Target-weighted model surprise | No | Target entropy | Unbounded in general |
| Forward KL | Target to model | No | 0 | Unbounded in general |
| Reverse KL | Model to target | No | 0 | Unbounded in general |
| JS divergence | Both distributions to their equal mixture | Yes | 0 | ln 2 nats, or 1 bit |
| Jeffreys divergence | Sum of the two direct KL directions | Yes | 0 | Unbounded in general |

</div>

For all sums, a zero-weight term contributes zero. A KL term is infinite if its numerator distribution assigns positive probability where its denominator distribution assigns zero. Implementations need numerically appropriate handling of these cases; adding an epsilon changes the exact quantity being computed.

## Further reading

- [Deep Learning, Chapter 3: Probability and Information Theory](https://www.deeplearningbook.org/contents/prob.html), especially the information-theory discussion of entropy, cross-entropy, and KL.
- [SciPy's Jensen–Shannon distance documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.jensenshannon.html), including its definition and logarithm-base option.
- [QAD, OPD, MOPD, and RLVR]({{ '/blog/2026/qad-opd-mopd-rlvr/' | relative_url }}) for how teacher-weighted and student-sampled objectives are used in training.
