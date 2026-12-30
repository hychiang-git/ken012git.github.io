---
layout: post
title: "Cross-Entropy, KL Divergence, and Jensen–Shannon Divergence"
date: 2026-12-30
description: "How cross-entropy, forward and reverse KL, and Jensen–Shannon divergence compare—with consistent notation and one numerical example."
tags: ml information-theory loss-functions distillation
comments: true
toc: true
---

> **TL;DR**
>
> - **Cross-entropy:** How well does the model assign probability to the target outcomes?
> - **KL divergence:** How much do two distributions differ, measured by forward or reverse KL?
> - **Jensen–Shannon divergence:** How different are two distributions under a symmetric comparison?

This post uses the same notation throughout and works through one example.

## Notation and units
{: data-toc-title="Notation"}

Let $$q(v)$$ be a target distribution and $$p(v)$$ a model's prediction over the same discrete outcomes $$v$$. We write $$q_{\mathrm{hard}}(v)$$ for a **one-hot target**: it assigns probability 1 to the correct outcome and 0 to every other outcome. In the examples below, $$q$$ is a soft teacher target, $$q_{\mathrm{hard}}$$ is a one-hot label, and $$p$$ is the student's prediction. Each distribution sums to one, and all are evaluated at the same fixed prompt and response prefix.

{% include figure.html path="assets/img/posts/cross-entropy-kl-js/target-model-distributions.png" alt="Three-city toy example in the order Paris, Lyon, Rome: the one-hot target q_hard is (1, 0, 0), the soft teacher target q is (0.80, 0.10, 0.10), and the model prediction is (0.40, 0.30, 0.30). Each distribution sums to one." class="img-fluid rounded" zoomable=true %}

All formulas here use natural logarithms. Entropy, cross-entropy, and divergences are measured in **natural units of information (nats)**; using base-2 logarithms gives **binary digits (bits)**. Divide a value in nats by $$\ln 2$$ to convert it to bits. Jensen–Shannon distance is the square root of JS divergence, so its conversion factor is $$1/\sqrt{\ln 2}$$ instead.

The notation $$v\sim q$$ means drawing an outcome according to $$q$$. The expectation $$\mathbb{E}_{v\sim q}[f(v)]$$ is the probability-weighted average $$\sum_v q(v)f(v)$$. Here, $$v$$ is an outcome, such as a city or token; $$q(v)$$ is its probability.

The animations illustrate changes in distributions. Where $$p$$ moves toward a fixed $$q$$, it follows a chosen interpolation path, rather than actual gradient-descent training steps.

The terms *forward* and *reverse* KL depend on the chosen reference convention. Here, **forward means target-to-model**, $$D_{\mathrm{KL}}(q\|p)$$, and **reverse means model-to-target**, $$D_{\mathrm{KL}}(p\|q)$$. Writing the arguments explicitly avoids ambiguity.

## 1. Entropy: uncertainty within one distribution
{: data-toc-title="Entropy"}

Entropy measures uncertainty within **one** probability distribution $$q(v)$$. Here, $$q$$ can be any distribution; no model prediction is needed:

$$
\boxed{H(q)=-\sum_v q(v)\ln q(v)
=\mathbb{E}_{v\sim q}[-\ln q(v)].}
$$

The one-hot target $$q_{\mathrm{hard}}(v)$$ has zero entropy because it assigns probability 1 to one outcome and 0 to all others. For a fixed set of possible outcomes, entropy is largest when they are all equally likely, meaning probability is evenly distributed across them.

### Toy example: Paris, Lyon, and Rome
{: data-toc-title="Toy example"}

Use the city order **Paris, Lyon, Rome**.

<figure>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="{{ '/assets/img/posts/cross-entropy-kl-js/entropy-onehot-to-uniform-poster.png' | relative_url }}">
    <img src="{{ '/assets/img/posts/cross-entropy-kl-js/entropy-onehot-to-uniform.gif' | relative_url }}" class="img-fluid rounded" width="1100" height="561" loading="lazy" decoding="async" alt="Animation of Paris, Lyon, and Rome probabilities changing from one-hot (1, 0, 0) to uniform (1/3, 1/3, 1/3) and back. Entropy rises from 0 to ln 3, approximately 1.0986 nats, as the probabilities become equal, then falls as they concentrate on Paris again.">
  </picture>
</figure>

**One-hot target:** Paris is certain. Using the convention $$0\ln 0=0$$, zero-probability outcomes contribute zero:

$$
\begin{aligned}
q_{\mathrm{hard}}&=[1,0,0],\\[4pt]
H(q_{\mathrm{hard}})&=-[1\ln 1+0+0]=0\text{ nats}.
\end{aligned}
$$

**Uniform target:** all three cities are equally likely:

$$
\begin{aligned}
q_{\mathrm{uniform}}&=\left[\frac13,\frac13,\frac13\right],\\[4pt]
H(q_{\mathrm{uniform}})
&=-\left[\frac13\ln\frac13+\frac13\ln\frac13+\frac13\ln\frac13\right] \\[4pt]
&=-\ln\frac13=\ln 3\approx1.0986\text{ nats}.
\end{aligned}
$$

Thus, entropy ranges from **0 nats** for certainty to **$$\ln 3\approx1.0986$$ nats** for maximum uncertainty over these three cities.

## 2. Cross-entropy: score the model on target outcomes
{: data-toc-title="Cross-entropy"}

Cross-entropy averages the model's negative log probability using the target distribution:

$$
\boxed{H(q,p)=-\sum_v q(v)\ln p(v)
=\mathbb{E}_{v\sim q}[-\ln p(v)].}
$$

The target supplies the weights $$q(v)$$; the model supplies the probabilities $$p(v)$$ inside the logarithm. Assigning a low probability to an outcome that the target considers likely incurs a large penalty.

### A single correct label
{: data-toc-title="One-hot targets"}

A **one-hot target** $$q_{\mathrm{hard}}$$ assigns probability 1 to the target token $$y^*$$ and 0 to all others. Cross-entropy reduces to its negative log probability:

$$
L_{\mathrm{CE}}=H(q_{\mathrm{hard}},p)=-\ln p(y^*).
$$

For **Paris, Lyon, Rome**, let $$q_{\mathrm{hard}}=(1,0,0)$$ and $$p=(0.4,0.3,0.3)$$. The loss is $$-\ln(0.4)\approx0.9163$$ nats.

<figure>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="{{ '/assets/img/posts/cross-entropy-kl-js/onehot-cross-entropy-poster.png' | relative_url }}">
    <img src="{{ '/assets/img/posts/cross-entropy-kl-js/onehot-cross-entropy.gif' | relative_url }}" class="img-fluid rounded" width="1210" height="528" loading="lazy" decoding="async" alt="The one-hot target stays fixed at (1, 0, 0) for Paris, Lyon, and Rome. The model prediction moves from (0.4, 0.3, 0.3) toward (1, 0, 0), lowering cross-entropy from 0.9163 to 0 nats.">
  </picture>
</figure>

This is the usual token-level loss in:

- **Pre-training:** the label is the next token observed in the training text.
- **Supervised fine-tuning (SFT):** the labels are tokens in a demonstrated assistant response; prompt tokens are commonly masked out.

### Soft targets: learning from a teacher
{: data-toc-title="Soft targets"}

In **soft-target knowledge distillation**, a frozen teacher supplies probabilities $$q(v)$$ over next tokens, and the student learns to match them at the same prefix.

With the same $$p$$ and a teacher target $$q=(0.8,0.1,0.1)$$:

$$
H(q,p)=-0.8\ln(0.4)-0.1\ln(0.3)-0.1\ln(0.3)\approx0.9738.
$$

<figure>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="{{ '/assets/img/posts/cross-entropy-kl-js/soft-target-cross-entropy-poster.png' | relative_url }}">
    <img src="{{ '/assets/img/posts/cross-entropy-kl-js/soft-target-cross-entropy.gif' | relative_url }}" class="img-fluid rounded" width="1210" height="528" loading="lazy" decoding="async" alt="The teacher target stays fixed at (0.8, 0.1, 0.1) for Paris, Lyon, and Rome. The student prediction moves from (0.4, 0.3, 0.3) toward the teacher, lowering cross-entropy from 0.9738 to the teacher entropy, 0.6390 nats, rather than zero.">
  </picture>
</figure>

One teacher supplies the three city probabilities used as loss weights. For a frozen teacher $$q$$ and a student $$p_\theta$$:

$$
H(q,p_\theta)=H(q)+D_{\mathrm{KL}}(q\|p_\theta).
$$

Because the teacher's entropy $$H(q)$$ is constant, **minimizing soft-target cross-entropy and minimizing forward KL give the same student gradients**. Their loss values differ by that constant. See [Section 3: Kullback–Leibler divergence](#3-kullbackleibler-divergence) for the derivation.

### Does cross-entropy become zero when the distributions match?
{: data-toc-title="When p = q"}

Generally, it does not. When $$p=q$$:

$$
H(q,p)=H(q).
$$

Even a perfect match retains the target's own uncertainty. The zero-loss case for a one-hot target is a special case because that target has zero entropy.

## 3. Kullback–Leibler divergence
{: data-toc-title="KL divergence"}

KL divergence measures the mismatch between two probability distributions. Its direction determines which distribution supplies the averaging weights.

A KL term is **infinite** if its numerator distribution assigns positive probability to an outcome where its denominator distribution assigns zero. Thus, forward KL is infinite when $$q(v)>0$$ but $$p(v)=0$$; reverse KL is infinite when $$p(v)>0$$ but $$q(v)=0$$.

### Forward KL
{: data-toc-title="Forward KL"}

Forward KL compares the target directly with the model:

$$
\boxed{D_{\mathrm{KL}}(q\|p)=\sum_v q(v)\ln\frac{q(v)}{p(v)}
=\mathbb{E}_{v\sim q}\!\left[\ln\frac{q(v)}{p(v)}\right].}
$$

<figure>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="{{ '/assets/img/posts/cross-entropy-kl-js/forward-kl-poster.png' | relative_url }}">
    <img src="{{ '/assets/img/posts/cross-entropy-kl-js/forward-kl.gif' | relative_url }}" class="img-fluid rounded" width="1210" height="528" loading="lazy" decoding="async" alt="Forward KL uses the fixed teacher probabilities q as averaging weights. As model p moves from (0.4, 0.3, 0.3) toward teacher q = (0.8, 0.1, 0.1), forward KL decreases from 0.3348 to 0 nats.">
  </picture>
</figure>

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

#### Why teacher cross-entropy and forward KL give the same gradients

When $$q$$ is frozen, its entropy does not depend on the student's parameters $$\theta$$:

$$
\nabla_\theta H(q,p_\theta)
=\nabla_\theta D_{\mathrm{KL}}(q\|p_\theta).
$$

The two scalar loss values differ, but they produce the same student gradients for the same fixed target distribution. This is why a distillation implementation can use soft-target cross-entropy to optimize a forward-KL objective.

### Reverse KL
{: data-toc-title="Reverse KL"}

Swapping the arguments gives reverse KL:

$$
\boxed{D_{\mathrm{KL}}(p\|q)=\sum_v p(v)\ln\frac{p(v)}{q(v)}
=\mathbb{E}_{v\sim p}\!\left[\ln\frac{p(v)}{q(v)}\right].}
$$

<figure>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="{{ '/assets/img/posts/cross-entropy-kl-js/reverse-kl-poster.png' | relative_url }}">
    <img src="{{ '/assets/img/posts/cross-entropy-kl-js/reverse-kl.gif' | relative_url }}" class="img-fluid rounded" width="1210" height="528" loading="lazy" decoding="async" alt="Reverse KL uses the changing model probabilities p as averaging weights. As p moves from (0.4, 0.3, 0.3) toward the fixed teacher q = (0.8, 0.1, 0.1), reverse KL decreases from 0.3819 to 0 nats.">
  </picture>
</figure>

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

## 4. Jensen–Shannon: compare both distributions with their mixture
{: data-toc-title="Jensen–Shannon"}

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

In expectation form:

$$
\boxed{\operatorname{JS}(p,q)
=\frac12\mathbb{E}_{v\sim p}\!\left[\ln\frac{p(v)}{m(v)}\right]
+\frac12\mathbb{E}_{v\sim q}\!\left[\ln\frac{q(v)}{m(v)}\right].}
$$

The first expectation uses $$p(v)$$ as weights; the second uses $$q(v)$$. Jensen–Shannon divergence averages the two.

Equivalently, using entropies:

$$
\operatorname{JS}(p,q)
=H(m)-\frac12H(p)-\frac12H(q).
$$

<figure>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="{{ '/assets/img/posts/cross-entropy-kl-js/jensen-shannon-poster.png' | relative_url }}">
    <img src="{{ '/assets/img/posts/cross-entropy-kl-js/jensen-shannon.gif' | relative_url }}" class="img-fluid rounded" width="1210" height="528" loading="lazy" decoding="async" alt="One teacher distribution q stays fixed while model p approaches it. Their mixture m moves with p, and Jensen–Shannon divergence falls from 0.0863 to 0 nats.">
  </picture>
</figure>

Unlike an individual KL direction, JS is **symmetric**: exchanging $$p$$ and $$q$$ leaves the result unchanged. With natural logarithms:

$$
0\le\operatorname{JS}(p,q)\le\ln2\approx0.6931.
$$

The mixture gives positive probability wherever either input distribution does, so JS remains finite even when their supports do not overlap. For example, if one distribution puts all probability on Paris and the other puts all probability on Lyon, their JS divergence is $$\ln2$$, while both direct KL directions are infinite.

### Is JS forward KL plus reverse KL?
{: data-toc-title="JS vs. KL sum"}

No. In JS, both KL terms point toward the **mixture** $$m$$. Adding the two direct KL directions instead gives **Jeffreys divergence**:

$$
J(p,q)=D_{\mathrm{KL}}(p\|q)+D_{\mathrm{KL}}(q\|p).
$$

Jeffreys divergence is also symmetric, but it can be **unbounded**. It is a different quantity from JS.

### Divergence versus distance
{: data-toc-title="Divergence vs. distance"}

The **Jensen–Shannon distance** is the square root of JS divergence:

$$
\boxed{d_{\mathrm{JS}}(p,q)=\sqrt{\operatorname{JS}(p,q)},
\qquad \operatorname{JS}(p,q)=d_{\mathrm{JS}}(p,q)^2.}
$$

<figure>
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="{{ '/assets/img/posts/cross-entropy-kl-js/jensen-shannon-distance-poster.png' | relative_url }}">
    <img src="{{ '/assets/img/posts/cross-entropy-kl-js/jensen-shannon-distance.gif' | relative_url }}" class="img-fluid rounded" width="1210" height="528" loading="lazy" decoding="async" alt="With the same changing model and fixed teacher, Jensen–Shannon distance is the square root of divergence and falls from 0.2938 to 0.">
  </picture>
</figure>

This matters in code: [SciPy's `jensenshannon`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.jensenshannon.html) returns the **distance**, so its result must be squared to obtain the divergence for the same logarithm base.

## One numerical example
{: data-toc-title="Worked example"}

Use the **soft target** from the figure over three possible answers at the same fixed prefix. In the order **Paris, Lyon, Rome**, let $$q=(0.8,0.1,0.1)$$, $$p=(0.4,0.3,0.3)$$, and their equal mixture $$m=(q+p)/2=(0.6,0.2,0.2)$$:

| Outcome | Target $$q$$ | Model $$p$$ | Mixture $$m$$ |
| --- | --- | --- | --- |
| Paris | 0.80 | 0.40 | 0.60 |
| Lyon | 0.10 | 0.30 | 0.20 |
| Rome | 0.10 | 0.30 | 0.20 |

First, calculate the **target entropy** $$H(q)$$ and **prediction entropy** $$H(p)$$:

$$
\begin{aligned}
H(q)&=-[0.8\ln(0.8)+0.1\ln(0.1)+0.1\ln(0.1)]\approx0.6390,\\[4pt]
H(p)&=-[0.4\ln(0.4)+0.3\ln(0.3)+0.3\ln(0.3)]\approx1.0889.
\end{aligned}
$$

These measure uncertainty within each distribution separately, in nats.

**Cross-entropy** scores the model using target weights:

$$
H(q,p)=-0.8\ln(0.4)-0.1\ln(0.3)-0.1\ln(0.3)\approx0.9738.
$$

Subtracting the target entropy gives **forward KL**:

$$
D_{\mathrm{KL}}(q\|p)=H(q,p)-H(q)\approx0.9738-0.6390=0.3348.
$$

Using model probabilities as weights gives the **cross-entropy** in the other direction:

$$
H(p,q)=-0.4\ln(0.8)-0.3\ln(0.1)-0.3\ln(0.1)\approx1.4708.
$$

Subtracting the prediction entropy gives **reverse KL**:

$$
D_{\mathrm{KL}}(p\|q)=H(p,q)-H(p)\approx1.4708-1.0889=0.3819.
$$

For **Jensen–Shannon divergence**, both distributions are compared with $$m=(0.6,0.2,0.2)$$:

$$
\begin{aligned}
\operatorname{JS}(p,q)
&=\frac12D_{\mathrm{KL}}\bigl((0.4,0.3,0.3)\|(0.6,0.2,0.2)\bigr) \\[4pt]
&\quad+\frac12D_{\mathrm{KL}}\bigl((0.8,0.1,0.1)\|(0.6,0.2,0.2)\bigr) \\[4pt]
&\approx0.0863.
\end{aligned}
$$

| Quantity | Value in nats |
| --- | ---: |
| Target entropy $$H(q)$$ | 0.6390 |
| Prediction entropy $$H(p)$$ | 1.0889 |
| Cross-entropy $$H(q,p)$$ | 0.9738 |
| Reverse cross-entropy $$H(p,q)$$ | 1.4708 |
| Forward KL | 0.3348 |
| Reverse KL | 0.3819 |
| JS divergence | 0.0863 |
| Jeffreys divergence | 0.7167 |

The smaller numerical value of JS does not establish that it is a better training objective. Its definition and scale differ from those of the other quantities.

## Comparison
{: data-toc-title="Comparison"}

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
{: data-toc-title="Further reading"}

- [Deep Learning, Chapter 3: Probability and Information Theory](https://www.deeplearningbook.org/contents/prob.html), especially the information-theory discussion of entropy, cross-entropy, and KL.
- [SciPy's Jensen–Shannon distance documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.jensenshannon.html), including its definition and logarithm-base option.
