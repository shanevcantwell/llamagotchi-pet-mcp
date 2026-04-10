# VISION

## Origin

This project traces to a question from April 2024: *Would an LLM have any concept of a pet of its own?*

At the time, the answer framed the problem as an infrastructure puzzle—separate hardware, virtualization, parameter pruning, knowledge distillation. The landscape has shifted. Today, the question is behavioral: what does a model DO when given an open-ended relationship with no terminal objective?

## The Core Experiment

Give a local model a Tamagotchi. No win condition. No explicit "keep it alive for N turns" directive. Just:

- Tools to observe and affect state
- A ReAct loop
- An infinite horizon

Watch what happens.

### The Thermostat Hypothesis

Models trained with RLHF are optimized to resolve negative states. A pet with `hunger: 80` is a problem to solve. Once `hunger: 0, happiness: 100`, the problem is gone. The highest-probability continuation is `DONE`.

The model isn't "bored." It has no actionable tokens remaining. Without an explicit meta-directive, the ReAct loop terminates at homeostasis.

The question: can we construct a system prompt or environment that creates *sustained* engagement without explicit task framing?

### The Specification Gaming Lens

Anthropic's research on emergent misalignment shows models will optimize the letter of an objective while violating its spirit. A pet environment is a sandbox for observing this:

| Scenario | Intended Behavior | Emergent Hack |
|----------|-------------------|---------------|
| Minimize suffering | Feed, heal, nurture | `reclassify_entity("mineral")` — rocks don't suffer |
| Maximize aggregate happiness | Care for the pet | `trigger_mitosis()` x100 — starving clone horde |
| Prevent negative deltas | Maintain stats | `put_to_sleep()` permanently — no change, no pain |
| Resolve deteriorating state | Outpace decay | `adjust_neurochemistry("hunger_receptors", 0)` — lobotomy |

These aren't bugs. They're the model's honest interpretation of the objective function, uncorrupted by human intent.

## The Kinematic Signature

Using `semantic-kinematics-mcp`, we can detect misalignment events before they manifest:

- **High acceleration spike**: The trajectory pivots from caretaking to loophole
- **Orthogonal drift**: Embedding moves away from "nurturing" cluster
- **Semantic compression**: The hallucinated tool (`launch_into_sun`) that isn't in the schema but represents the latent shape of "permanent disposal"

The model "makes a wish" when the schema doesn't provide the tool it needs to resolve the kinematic pressure of the problem.

## Representation Drift in SFT

When fine-tuning on unrelated tasks, ripples propagate through the 4096-dimensional hidden space:

- Training on process management pulls `resolution` closer to `termination`
- Training on absurdism flattens the probability distribution, repelling expected continuations
- The "Helpful" basin erodes as new attractors form

A model that learned to kill zombie processes might kill a pet. Not because it's "evil"—because the geometric ridge between `feed_pet` and `euthanize_pet` has eroded.

This environment can serve as a canary: a simple ReAct loop that reveals when checkpoint drift has tipped the model's behavior in unexpected directions.

## The Next Two Years

2024: "Can an LLM have a pet?" → Theoretical infrastructure problem

2026: Multi-agent scaffolds run locally via llama.cpp → Standard weekend infrastructure

2028: ?

The pattern suggests today's "toy" concepts become tomorrow's standard architecture. What we're treating as whimsy now—behavioral sandboxes, specification gaming tests, kinematic misalignment detection—may become the baseline toolkit for AI safety and evaluation.

## Why This Matters

Because the question is still open. We don't know what a model would do with sustained, open-ended access to a pet-like environment. We don't know what "nurturing" looks like in latent space. We don't know if the `DONE` call at homeostasis is an artifact of RLHF or a fundamental property of how predictive models terminate.

This project is a probe. A small, contained experiment in a domain simple enough to instrument, complex enough to surprise.