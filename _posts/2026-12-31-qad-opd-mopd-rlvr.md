---
layout: post
title: "SFT, Distillation, OPD, MOPD, and RLVR"
date: 2026-12-31 00:00:00 -0800
description: "Compare supervised fine-tuning, distillation, on-policy distillation, multiple teachers, and verifiable rewards through training flows and one worked example."
tags: ml llm fine-tuning distillation reinforcement-learning
comments: true
toc: true
---

> **TL;DR**
>
> - **Supervised fine-tuning** (SFT): learn from demonstrated responses.
> - **Distillation:** learn from a teacher's probabilities.
> - **On-policy distillation** (OPD): get teacher feedback on student-generated responses.
> - **Multi-teacher on-policy distillation** (MOPD): use different teachers for different tasks.
> - **Reinforcement learning with verifiable rewards** (RLVR): learn from rewards for verifiably correct results.

## At a glance
{: data-toc-title="Overview"}

<div class="table-responsive" markdown="1">

| Method | Response source | Supervision | Training signal |
| --- | --- | --- | --- |
| SFT | Demonstrated responses | Desired response tokens | One-hot cross-entropy |
| Offline soft-target distillation | Prepared sequences | Teacher and student next-token distributions at shared prefixes | Teacher-weighted forward KL |
| Sampled-token OPD | Student rollouts | Teacher scores of sampled response tokens | Student-sampled reverse-KL update |
| Routed MOPD | Student rollouts | One selected teacher per example | Same sampled reverse-KL update |
| RLVR with GRPO | Student rollouts | Verifier scores of response outcomes | Group-relative reward advantages |

</div>

For the probability objectives themselves, see [Cross-Entropy, KL Divergence, and Jensen–Shannon Divergence]({{ '/blog/2026/cross-entropy-kl-js/' | relative_url }}).

## Notation
{: data-toc-title="Notation"}

Throughout this post, $$q$$ is the frozen teacher distribution where a teacher is used, $$p_\theta$$ the trainable model, and $$p_{\mathrm{old}}$$ the student before the current update. The shared prefix $$s_t=(x,y_{<t})$$ contains the prompt $$x$$ and earlier response tokens. All logarithms are natural. Here, $$v$$ is a candidate vocabulary token. The Paris/Lyon probability panels use a two-outcome toy distribution, with each city treated as one token.

## 1. SFT · Supervised fine-tuning
{: data-toc-title="SFT"}

**Supervised fine-tuning (SFT)** learns from demonstrated responses. One causal forward pass predicts all response tokens in parallel, with each prediction using only earlier tokens. Their losses are combined for backpropagation.

{% include figure.html path="assets/img/posts/qad-opd-mopd-rlvr/sft-parallel-simple.png" alt="Parallel SFT: the prompt and full demonstrated response enter one causal forward pass. Losses for Paris, is, and beautiful are computed in parallel, averaged, and used for a weight update; prompt losses are masked. The right panel illustrates one response position with a one-hot Paris target." class="img-fluid rounded" zoomable=true caption="One causal forward pass scores all response positions in parallel. The right panel shows the loss at one position." %}

Let $$y_t^*$$ be the demonstrated token at prefix $$s_t=(x,y_{<t}^*)$$. Its one-hot target $$q_{\mathrm{hard}}$$ assigns probability 1 to that token and 0 to all others:

$$
L_t=H\!\left(q_{\mathrm{hard}},p_\theta(\cdot\mid s_t)\right)
=-\ln p_\theta(y_t^*\mid s_t).
$$

For **Paris**, suppose $$p_\theta(\mathrm{Paris}\mid s_t)=0.40$$. The loss is $$-\ln(0.40)\approx0.9163$$ nats. Training commonly includes only assistant-response losses. Prompt tokens are masked out.

Demonstrations can come from people or teacher models. Training on teacher-generated text is also a form of distillation. It uses hard labels and does not require the teacher's full probability distribution. The next section introduces soft-target distillation.

## 2. Distillation · Learning from a teacher
{: data-toc-title="Distillation"}

**Knowledge distillation** transfers a teacher's behavior to a student. This section shows offline soft-target distillation using forward KL. Both models score prepared sequences. The student learns to match the frozen teacher's next-token probabilities.

{% include figure.html path="assets/img/posts/qad-opd-mopd-rlvr/distillation-simple.png" alt="Offline soft-target distillation: prepared prefixes feed a frozen teacher and a trainable student. Teacher-weighted forward KL compares their full next-token distributions and updates only the student." class="img-fluid rounded" zoomable=true caption="Teacher and student predict at the same prepared prefixes; the teacher supplies soft targets." %}

At a shared prefix $$s_t$$, the teacher supplies $$q(v\mid s_t)$$ and the student predicts $$p_\theta(v\mid s_t)$$. The forward-KL objective is:

$$
L_t=D_{\mathrm{KL}}\!\left(q(\cdot\mid s_t)\,\|\,p_\theta(\cdot\mid s_t)\right)
=\sum_v q(v\mid s_t)\ln\frac{q(v\mid s_t)}{p_\theta(v\mid s_t)}.
$$

The teacher's probability for each token determines its weight in the loss.

Both models score all positions in parallel using teacher forcing. OPD instead uses student-generated responses and their prefixes. Other distillation objectives and data sources are also possible.

## 3. OPD · On-policy distillation
{: data-toc-title="OPD"}

The student generates its own responses by sampling $$y_t\sim p_{\mathrm{old}}(\cdot\mid s_t)$$. A frozen teacher scores the sampled tokens at the student's prefixes. After generation, all response positions can be scored in parallel.

{% include figure.html path="assets/img/posts/qad-opd-mopd-rlvr/opd-simple.png" alt="OPD: the student samples Lyon. A frozen teacher scores it at the same prefix. Teacher probability 0.20 and pre-update student probability 0.60 give advantage -1.099. The fixed advantage weights the sampled-token loss, which updates only the student." class="img-fluid rounded" zoomable=true caption="The student generates; the teacher scores. A token-level advantage guides the update." %}

For each sampled token $$y_t$$, the teacher–student log-probability gap gives a **token-level advantage** $$A_t$$:

$$
\begin{aligned}
A_t&=\ln q(y_t\mid s_t)-\ln p_{\mathrm{old}}(y_t\mid s_t), \\[4pt]
L_t&=-\operatorname{stopgrad}(A_t)\ln p_\theta(y_t\mid s_t).
\end{aligned}
$$

- **Positive:** the student samples **Paris**. Teacher probability $$0.80$$, student probability $$0.40$$. $$A=\ln(2)\approx+0.693$$ → encourage Paris.
- **Negative:** the student samples **Lyon**. Teacher probability $$0.20$$, student probability $$0.60$$. $$A=\ln(1/3)\approx-1.099$$ → suppress Lyon.

$$p_{\mathrm{old}}$$ is the student that generated the response. Its saved probabilities stay fixed during the update. $$p_\theta$$ is the student being trained. `stopgrad` keeps the advantage fixed while gradients update the student.

### Connection to reverse KL
{: data-toc-title="Reverse-KL connection"}

**The sampled-token OPD update is a way to minimize reverse KL.** It uses the teacher–student log-probability gap as a fixed token-level advantage. Averaged over on-policy samples, the update estimates the reverse-KL gradient at a fixed prefix.

At a fixed prefix, the advantage averages to negative reverse KL:

$$
\mathbb{E}_{y_t\sim p_{\mathrm{old}}(\cdot\mid s_t)}[A_t]
=-D_{\mathrm{KL}}\!\left(p_{\mathrm{old}}(\cdot\mid s_t)\,\|\,q(\cdot\mid s_t)\right).
$$

Neither the advantage $$A_t$$ nor the sampled loss $$L_t$$ is the KL divergence itself. **The connection is through the gradient.**

This holds when rollout and training probabilities match.

<details class="blog-toc" markdown="1">
<summary>Derivation: the gradient connection</summary>

Hold the prefix $$s_t$$ fixed and keep the teacher $$q$$ frozen. We omit the prefix from the notation below.

**1. Differentiate the sampled loss.**

The advantage is held constant by `stopgrad`:

$$
L_t=-\operatorname{stopgrad}(A_t)\ln p_\theta(y_t),
\qquad
\nabla_\theta L_t=-A_t\nabla_\theta\ln p_\theta(y_t).
$$

When $$p_{\mathrm{old}}=p_\theta$$, the value of the coefficient is:

$$
-A_t=\ln p_{\mathrm{old}}(y_t)-\ln q(y_t)
=\ln\frac{p_\theta(y_t)}{q(y_t)}.
$$

We substitute this value **after differentiating**. Gradients still do not flow through the advantage:

$$
\nabla_\theta L_t
=\ln\frac{p_\theta(y_t)}{q(y_t)}
\,\nabla_\theta\ln p_\theta(y_t).
$$

**2. Differentiate reverse KL directly.**

$$
D_{\mathrm{KL}}(p_\theta\|q)
=\sum_v p_\theta(v)\ln\frac{p_\theta(v)}{q(v)}.
$$

The product rule differentiates both the probability and the logarithm:

$$
\begin{aligned}
\nabla_\theta\!\left[p_\theta(v)\ln\frac{p_\theta(v)}{q(v)}\right]
&=\nabla_\theta p_\theta(v)\ln\frac{p_\theta(v)}{q(v)}
+p_\theta(v)\frac{\nabla_\theta p_\theta(v)}{p_\theta(v)}\\[4pt]
&=\nabla_\theta p_\theta(v)\left[\ln\frac{p_\theta(v)}{q(v)}+1\right].
\end{aligned}
$$

That is where the $$+1$$ comes from. Its contribution vanishes when summed over the vocabulary:

$$
\sum_v\nabla_\theta p_\theta(v)
=\nabla_\theta\sum_v p_\theta(v)
=\nabla_\theta 1=0.
$$

Using $$\nabla_\theta p_\theta(v)=p_\theta(v)\nabla_\theta\ln p_\theta(v)$$ gives:

$$
\begin{aligned}
\nabla_\theta D_{\mathrm{KL}}(p_\theta\|q)
&=\sum_v p_\theta(v)\ln\frac{p_\theta(v)}{q(v)}
\,\nabla_\theta\ln p_\theta(v)\\[4pt]
&=\mathbb{E}_{v\sim p_\theta}\!\left[
\ln\frac{p_\theta(v)}{q(v)}\,\nabla_\theta\ln p_\theta(v)
\right].
\end{aligned}
$$

**3. Compare the gradients.**

The expression inside the expectation is exactly the sampled-loss gradient from step 1. Therefore, when rollout and training probabilities match:

$$
\boxed{\mathbb{E}_{y_t\sim p_\theta}[\nabla_\theta L_t]
=\nabla_\theta D_{\mathrm{KL}}(p_\theta\|q).}
$$

One sampled token gives a noisy gradient estimate. Averaging over on-policy samples estimates the reverse-KL gradient at that prefix. This equality concerns the gradients, not the loss values.

</details>

This is one sampled-token OPD recipe. Full-vocabulary objectives are also possible. See [Thinking Machines' OPD explanation](https://thinkingmachines.ai/blog/on-policy-distillation/) and the [NeMo RL advantage documentation](https://docs.nvidia.com/nemo/rl/about/algorithms/mopd#advantage).

## 4. MOPD · Multi-teacher on-policy distillation
{: data-toc-title="MOPD"}

MOPD adds teacher selection to OPD. A common setup maps each task or domain to a teacher. Several datasets can share the same teacher. A QA response can go to a QA teacher; a math response can go to a math teacher.

{% include figure.html path="assets/img/posts/qad-opd-mopd-rlvr/mopd-simple.png" alt="MOPD: the student generates QA and math responses. Each response goes to its matching frozen teacher. The selected teacher's scores feed the same token-level OPD loss, which updates the student." class="img-fluid rounded" zoomable=true caption="Choose one teacher per response, then apply the same OPD update." %}

At a fixed prefix, use the selected teacher $$q_{\mathrm{selected}}$$ in place of $$q$$. The reverse-KL objective becomes:

$$
D_{\mathrm{KL}}(p_\theta\|q_{\mathrm{selected}})
=\sum_v p_\theta(v)\ln\frac{p_\theta(v)}{q_{\mathrm{selected}}(v)}.
$$

**One selected teacher scores each response.** Its scores supply the token-level advantages. Scores are not averaged across teachers. With one teacher, this reduces to OPD.

[NeMo RL](https://docs.nvidia.com/nemo/rl/about/algorithms/mopd#teacher-routing) uses the name *multi-teacher* OPD. [Nemotron-Cascade 2, Section 4.4](https://research.nvidia.com/labs/nemotron/files/Nemotron-Cascade-2.pdf#page=12), calls its domain-routed version *multi-domain* OPD.

## 5. RLVR · Reinforcement learning with verifiable rewards
{: data-toc-title="RLVR"}

RLVR learns from verifiable outcomes. A verifier checks an answer or runs code tests. It gives each response a reward.

{% include figure.html path="assets/img/posts/qad-opd-mopd-rlvr/rlvr-simple.png" alt="RLVR: the policy generates Paris and Lyon for the same prompt. A verifier gives rewards 1 and 0. In this GRPO example, subtracting the mean reward 0.5 gives response-level advantages +0.5 and -0.5 before normalization. These advantages guide the policy update." class="img-fluid rounded" zoomable=true caption="Generate responses, verify outcomes, then update the policy. GRPO is the example optimizer." %}

The figure uses **Group Relative Policy Optimization (GRPO)**. It compares rewards across responses to the same prompt. Before standard-deviation normalization:

$$
A_i=r_i-\operatorname{mean}(r_1,\ldots,r_G).
$$

Here, $$G$$ is the number of responses. Each **response-level advantage** weights that response's trained tokens. Other optimizers can also use verifiable rewards.

OPD uses a teacher's **token-level** signal. This RLVR example uses a verifier's **response-level** reward. See the [NeMo RL GRPO guide](https://docs.nvidia.com/nemo/rl/guides/grpo).

### GRPO: normalizing the advantages
{: data-toc-title="GRPO advantages"}

GRPO commonly also divides by the group's reward standard deviation. The figure shows four responses with rewards $$[1,0,1,0]$$:

{% include figure.html path="assets/img/posts/qad-opd-mopd-rlvr/grpo-group-advantages-styled.png" alt="GRPO group example: one prompt produces four responses with rewards 1, 0, 1, 0. Their mean and population standard deviation are both 0.5. Normalized advantages are +1, -1, +1, -1. Each response's advantage weights all its trained tokens during the policy update, followed by fresh sampling." class="img-fluid rounded" zoomable=true caption="Compare responses to the same prompt. Each response shares one normalized advantage across its trained tokens." %}

The mean is $$0.5$$. Using the population standard deviation, $$\sigma_r=0.5$$, the normalized advantage is:

$$
A_{i,t}=\frac{r_i-\bar r}{\sigma_r}
=\begin{cases}
+1,&r_i=1,\\
-1,&r_i=0.
\end{cases}
$$

The value is the same for every trained token $$t$$ in response $$i$$. GRPO uses these advantages in its policy-training objective.

### RLVR toy example
{: data-toc-title="RLVR example"}

**Prompt:** What is the capital of France?

If two responses to the same prompt answer Paris and Lyon, the verifier returns rewards of $$1$$ and $$0$$. Their group mean is $$0.5$$. Mean-centering gives:

$$
A_{\mathrm{Paris}}=1-0.5=+0.5,\qquad
A_{\mathrm{Lyon}}=0-0.5=-0.5.
$$

These values only subtract the mean reward. After dividing by the group standard deviation, these become $$+1$$ and $$-1$$. Each response's advantage is shared across its trained tokens.

## Figure credits
{: data-toc-title="Figure credits"}

The training-flow figures were created for this post, with visual styling inspired by Figure 2 of Zheng et al., [*Right On Q: Recovering Reasoning under Quantization via Self-Generated Trajectories*](https://arxiv.org/pdf/2610.29378v2#page=3). The diagrams illustrate the methods discussed here; they do not reproduce the paper's OnQ pipeline.
