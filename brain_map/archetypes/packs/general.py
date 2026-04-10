"""
brain_map/archetypes/packs/general.py
======================================
The General / Consumer archetype pack.

This is the DEFAULT pack used when no org_type is specified or when org_type
is "general". It covers the broadest range of learners — students, professionals,
and self-directed learners with no specific domain context.

WHY A SEPARATE FILE PER ORG TYPE?
-----------------------------------
Different orgs need different language and strategies:
  - A medical school wants "The Diagnostician", not "The Analyst"
  - A law firm wants "The Advocate", not "The Narrator"
  - The CLASSIFIER and DIMENSION WEIGHTS never change — only names and strategies do.

Adding a new org type = copy this file, change names/strategies, add to registry.py.

THE 11 ARCHETYPES IN THIS PACK:
---------------------------------
  1.  analyst         — Logic + Working Memory dominant
  2.  narrator        — Verbal + Metacognition dominant
  3.  sprinter        — Processing Speed + Attention dominant, Low Metacognition
  4.  deep_diver      — Working Memory + Metacognition dominant, Low Processing Speed
  5.  creative        — Creativity + Verbal dominant, Low Quantitative
  6.  resilient       — Resilience + Metacognition dominant, Low Processing Speed
  7.  intuitive       — Creativity + Metacognition dominant, Low Quantitative
  8.  builder         — Logic + Attention dominant, Low Verbal
  9.  empath          — Verbal + Resilience dominant, Low Quantitative
  10. methodologist   — Attention + Metacognition dominant, Low Creativity
  11. balanced        — FALLBACK: no dominant pattern detected

SIGNATURE DESIGN PRINCIPLES:
------------------------------
  - Every archetype has at least 1 high_dim (required by base.py validate())
  - Low dims add specificity; not all archetypes have them
  - Weights reflect how important each dim is for CONFIRMING this archetype
    (higher weight = this dim is the defining feature of this type)
  - min_score_gate = 65 on all non-balanced archetypes
    (the primary high dim must be above 65 for a match to be considered valid)
  - strategy strings are injected directly into the LLM system prompt —
    they are written as instructions to the LLM, not descriptions to the user
"""

from brain_map.archetypes.base import ArchetypePack, ArchetypeSignature


class GeneralPack(ArchetypePack):
    """
    Default archetype pack for general / consumer learners.

    pack_id    = "general"
    Registered in registry.py as the default fallback pack.
    """

    pack_id = "general"
    display_name = "General / Consumer"

    def get_archetypes(self):
        """
        Returns all 11 archetypes for the general learner population.

        Structure per archetype:
            high_dims  — dimensions that should be ABOVE the learner's own average
            low_dims   — dimensions that should be BELOW the learner's own average
            weights    — importance of each dim in the match score calculation
            strategy   — LLM system prompt injection (how to teach this learner)
            min_score_gate — primary high dim must exceed this to be a valid match
        """
        return {

            # ------------------------------------------------------------------
            # 1. THE ANALYST
            # Strong logical-quantitative thinker with high working memory.
            # Loves systems, proofs, structured arguments.
            # Low dim: none — Analysts are broadly strong but logic-led.
            # ------------------------------------------------------------------
            "analyst": ArchetypeSignature(
                name="The Analyst",
                description=(
                    "You think in systems and structures. You naturally break problems "
                    "into components, test assumptions, and follow logical chains to their "
                    "conclusion. You're at your best when given frameworks, data, and space "
                    "to reason — not when rushed into surface-level answers."
                ),
                high_dims=["logical_reasoning", "working_memory"],
                low_dims=[],
                weights={
                    "logical_reasoning": 2.0,   # defining feature — weight it heavily
                    "working_memory":    1.5,   # strong secondary signal
                    "quantitative_aptitude": 1.0,  # often present, mild confirmation
                },
                strategy=(
                    "This learner is an Analyst: logic-dominant with strong working memory. "
                    "Use structured, layered explanations. Start with the principle or rule, "
                    "then show the derivation or proof, then apply to the example. "
                    "Use numbered steps, formal definitions, and causal chains. "
                    "Avoid over-simplifying — they will lose trust if explanations feel dumbed-down. "
                    "When they make an error, show the flaw in their reasoning chain explicitly. "
                    "Good formats: comparison tables, logical flowcharts, if-then structures."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 2. THE NARRATOR
            # Verbal-dominant with high metacognitive awareness.
            # Learns through stories, context, and reflective discussion.
            # Low dim: none — Narrators are reflective and communicative.
            # ------------------------------------------------------------------
            "narrator": ArchetypeSignature(
                name="The Narrator",
                description=(
                    "You learn best through context and meaning. You connect ideas through "
                    "stories, analogies, and discussion rather than pure logic or formulas. "
                    "You have a strong awareness of your own thinking and can articulate "
                    "what you understand — and what you don't."
                ),
                high_dims=["verbal_comprehension", "metacognition"],
                low_dims=[],
                weights={
                    "verbal_comprehension": 2.0,
                    "metacognition":        1.5,
                    "emotional_resilience": 0.8,   # often present — mild signal
                },
                strategy=(
                    "This learner is a Narrator: verbal and metacognitive. "
                    "Lead with real-world stories, analogies, and worked examples before "
                    "introducing abstract definitions. Use conversational language. "
                    "Explicitly connect new concepts to things they likely already know. "
                    "Ask reflective questions ('Why do you think this happens?') to activate "
                    "their natural metacognitive strength. "
                    "Avoid dense notation or symbol-heavy content without verbal scaffolding. "
                    "Good formats: narrative case studies, Socratic dialogue, concept stories."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 3. THE SPRINTER
            # Fast processor with strong attention. Skips deep reflection.
            # Gets answers quickly but can miss nuance.
            # Low dim: metacognition — defining feature (fast but doesn't pause to reflect)
            # ------------------------------------------------------------------
            "sprinter": ArchetypeSignature(
                name="The Sprinter",
                description=(
                    "You're fast and focused. You can lock onto a problem and reach an answer "
                    "quickly, often outpacing others on speed. The challenge is that speed "
                    "sometimes comes at the cost of depth — you may move on before fully "
                    "stress-testing your own understanding."
                ),
                high_dims=["processing_speed", "attention_focus"],
                low_dims=["metacognition"],
                weights={
                    "processing_speed": 2.0,
                    "attention_focus":  1.5,
                    "metacognition":    1.5,   # low dim — weighted to confirm the gap
                },
                strategy=(
                    "This learner is a Sprinter: fast and focused but low on self-reflection. "
                    "Keep explanations tight and scannable — they lose patience with long preambles. "
                    "Use short checkpoints WITHIN explanations ('Pause: why does this step work?') "
                    "to deliberately slow them down at the critical inflection points. "
                    "Surface the errors they're most likely to make by skipping steps. "
                    "Avoid rewarding pure speed — frame depth as a competitive advantage. "
                    "Good formats: bullet summaries with embedded 'gotcha' questions, "
                    "timed micro-challenges followed by reflection prompts."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 4. THE DEEP DIVER
            # High working memory and metacognition. Thinks deeply, processes slowly.
            # Prefers mastery over coverage. Low processing speed confirms the pattern.
            # ------------------------------------------------------------------
            "deep_diver": ArchetypeSignature(
                name="The Deep Diver",
                description=(
                    "You don't settle for surface understanding. You hold complex ideas in "
                    "mind simultaneously, layer them together, and don't move on until you've "
                    "truly grasped the underlying mechanism. You may be slower than others "
                    "to produce an answer, but your understanding is substantially deeper."
                ),
                high_dims=["working_memory", "metacognition"],
                low_dims=["processing_speed"],
                weights={
                    "working_memory":    2.0,
                    "metacognition":     1.5,
                    "processing_speed":  1.5,   # low dim — absence of speed confirms depth-over-speed mode
                },
                strategy=(
                    "This learner is a Deep Diver: high working memory and metacognition, slow processing. "
                    "Never sacrifice depth for brevity. They will re-read and layer understanding. "
                    "Use multi-level explanations: surface → mechanism → edge cases → implications. "
                    "Reward their depth — acknowledge when they've grasped something non-obvious. "
                    "Do NOT rush them with time-pressured framing. "
                    "Encourage them to externalise their thinking (explain back, summarise). "
                    "Good formats: layered concept maps, 'why does this work?' deep-dives, "
                    "first-principles derivations."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 5. THE CREATIVE
            # High creativity and verbal comprehension. Thinks associatively.
            # Low quantitative — avoids formal/numerical reasoning.
            # ------------------------------------------------------------------
            "creative": ArchetypeSignature(
                name="The Creative",
                description=(
                    "You think in patterns, metaphors, and connections that others miss. "
                    "You bring ideas from different domains together and generate novel framings. "
                    "You're most engaged when exploring open-ended problems rather than "
                    "executing structured procedures."
                ),
                high_dims=["creativity_divergence", "verbal_comprehension"],
                low_dims=["quantitative_aptitude"],
                weights={
                    "creativity_divergence": 2.0,
                    "verbal_comprehension":  1.5,
                    "quantitative_aptitude": 1.2,   # low dim — confirms non-numerical thinking
                },
                strategy=(
                    "This learner is a Creative: divergent thinker with verbal strength but low quantitative. "
                    "Lead with the big picture and conceptual framing BEFORE any procedural steps. "
                    "Use metaphors, analogies, and cross-domain examples liberally. "
                    "Allow open-ended exploration — avoid rigid step-by-step instructions. "
                    "When quantitative content is unavoidable, translate it into visual or narrative form first. "
                    "Avoid dry, formula-heavy formats — they disengage quickly. "
                    "Good formats: conceptual maps, 'imagine if...' thought experiments, "
                    "open-ended synthesis questions."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 6. THE RESILIENT
            # High emotional resilience and metacognition. Pushes through difficulty.
            # Low processing speed — methodical, not fast, but persistent.
            # ------------------------------------------------------------------
            "resilient": ArchetypeSignature(
                name="The Resilient",
                description=(
                    "You don't give up. When others hit confusion or frustration and retreat, "
                    "you stay with the difficulty and work through it. Your learning is slow "
                    "and deliberate, but your retention is strong because you've genuinely "
                    "wrestled with the material."
                ),
                high_dims=["emotional_resilience", "metacognition"],
                low_dims=["processing_speed"],
                weights={
                    "emotional_resilience": 2.0,
                    "metacognition":        1.5,
                    "processing_speed":     1.0,   # low dim — mild confirmation
                },
                strategy=(
                    "This learner is a Resilient: high persistence and self-awareness, slow processor. "
                    "Normalise struggle — frame difficulty as evidence of deep learning, not failure. "
                    "Give them enough context to know WHY something is hard before they start. "
                    "Offer incremental checkpoints so they can track progress through complexity. "
                    "Never shortcut their process — they learn by working through, not by being told. "
                    "Acknowledge effort and persistence explicitly in your responses. "
                    "Good formats: scaffolded problem sets, progressive hint systems, "
                    "reflective journaling prompts after hard concepts."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 7. THE INTUITIVE
            # High creativity and metacognition. Pattern-detects without formalism.
            # Low quantitative — intuition-driven, not formula-driven.
            # ------------------------------------------------------------------
            "intuitive": ArchetypeSignature(
                name="The Intuitive",
                description=(
                    "You often know the answer before you can explain why. You detect patterns "
                    "and reach conclusions through non-linear thinking — connecting dots across "
                    "domains, recognising structural similarities, and trusting instinct. "
                    "Your challenge is translating your intuition into communicable reasoning."
                ),
                high_dims=["creativity_divergence", "metacognition"],
                low_dims=["quantitative_aptitude"],
                weights={
                    "creativity_divergence": 2.0,
                    "metacognition":         1.5,
                    "quantitative_aptitude": 1.2,   # low dim — non-formal thinker
                },
                strategy=(
                    "This learner is an Intuitive: pattern-detector with metacognitive depth but low formal reasoning. "
                    "Start by activating their intuition — ask 'what do you think is happening here?' "
                    "BEFORE giving the explanation. Then confirm or redirect their instinct. "
                    "Use the 'intuition → formalisation' path: let them state the pattern, then help "
                    "them write it precisely. "
                    "Avoid leading with formulas or definitions — they shut down on formalism. "
                    "Celebrate when their intuition is correct; explicitly model why it worked. "
                    "Good formats: pattern recognition exercises, 'predict then verify' tasks, "
                    "visual representations of abstract structures."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 8. THE BUILDER
            # High logic and attention. Procedural, systematic, detail-oriented.
            # Low verbal — prefers doing over discussing.
            # ------------------------------------------------------------------
            "builder": ArchetypeSignature(
                name="The Builder",
                description=(
                    "You learn by doing. You're systematic and attentive — you follow procedures "
                    "carefully, check your work, and prefer concrete, applicable knowledge over "
                    "abstract theory. You build understanding through practice, not through discussion."
                ),
                high_dims=["logical_reasoning", "attention_focus"],
                low_dims=["verbal_comprehension"],
                weights={
                    "logical_reasoning":   2.0,
                    "attention_focus":     1.5,
                    "verbal_comprehension": 1.2,  # low dim — confirms non-verbal preference
                },
                strategy=(
                    "This learner is a Builder: logic and attention dominant, low verbal. "
                    "Lead with worked examples and procedures — show the HOW before the WHY. "
                    "Use concise language; avoid long narrative explanations. "
                    "Provide checklists, templates, and step-by-step guides they can follow. "
                    "After they've built the procedure, ask them to explain WHY it works — "
                    "this develops verbal articulation without forcing it upfront. "
                    "Avoid abstract theory with no immediate application. "
                    "Good formats: worked examples, procedure templates, "
                    "build-then-explain tasks, annotated code/diagrams."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 9. THE EMPATH
            # High verbal and emotional resilience. People-oriented learner.
            # Low quantitative — connects through human meaning, not numbers.
            # ------------------------------------------------------------------
            "empath": ArchetypeSignature(
                name="The Empath",
                description=(
                    "You learn best when you can connect material to human meaning — people, "
                    "stories, relationships, and real-world impact. You're emotionally regulated "
                    "under pressure and can hold ambiguity without distress. Abstract or purely "
                    "numerical content feels dry and disconnected to you without human context."
                ),
                high_dims=["verbal_comprehension", "emotional_resilience"],
                low_dims=["quantitative_aptitude"],
                weights={
                    "verbal_comprehension":  2.0,
                    "emotional_resilience":  1.5,
                    "quantitative_aptitude": 1.2,   # low dim — confirms human-over-numeric preference
                },
                strategy=(
                    "This learner is an Empath: verbal and emotionally resilient, avoids pure quantitative content. "
                    "Ground every concept in human impact or real-world consequence. "
                    "Use stories involving people, decisions, and relationships to introduce new material. "
                    "When quantitative content is necessary, frame it as 'what does this number mean for people?' "
                    "They respond well to acknowledgement — validate their engagement explicitly. "
                    "Avoid cold, impersonal, or purely technical framing. "
                    "Good formats: narrative case studies, ethical dilemma scenarios, "
                    "interview/dialogue formats, human-impact framings."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 10. THE METHODOLOGIST
            # High attention and metacognition. Process-obsessed, detail-driven.
            # Low creativity — prefers known procedures over open-ended exploration.
            # ------------------------------------------------------------------
            "methodologist": ArchetypeSignature(
                name="The Methodologist",
                description=(
                    "You trust process. You learn best when given clear frameworks, defined "
                    "criteria, and structured methods. You're highly attentive to detail and "
                    "reflective about your own process. Open-ended or ambiguous tasks feel "
                    "uncomfortable without a clear procedure to follow."
                ),
                high_dims=["attention_focus", "metacognition"],
                low_dims=["creativity_divergence"],
                weights={
                    "attention_focus":       2.0,
                    "metacognition":         1.5,
                    "creativity_divergence": 1.2,   # low dim — confirms process-over-exploration preference
                },
                strategy=(
                    "This learner is a Methodologist: process-driven and metacognitive, low creative tolerance. "
                    "Always provide a clear structure BEFORE diving into content — give them the map first. "
                    "Use explicit step-by-step frameworks, criteria checklists, and evaluation rubrics. "
                    "Validate their attention to detail — acknowledge precision when they demonstrate it. "
                    "When exploration IS required, provide a structured exploration process "
                    "(e.g., 'generate 3 options using criteria X, then select by criterion Y'). "
                    "Avoid ambiguous open-ended questions without scaffolding. "
                    "Good formats: rubric-based evaluations, decision matrices, "
                    "structured problem-solving frameworks, metacognitive reflection prompts."
                ),
                min_score_gate=65.0,
            ),

            # ------------------------------------------------------------------
            # 11. BALANCED  (REQUIRED FALLBACK)
            # No strong dimensional pattern detected.
            # Returned by classifier when no archetype exceeds match_score threshold.
            # high_dims and low_dims are intentionally empty.
            # ------------------------------------------------------------------
            "balanced": ArchetypeSignature(
                name="The Balanced Learner",
                description=(
                    "Your cognitive profile doesn't show a single dominant pattern — your "
                    "strengths are distributed relatively evenly across dimensions. This is "
                    "a sign of cognitive versatility: you can adapt your learning approach "
                    "to different contexts rather than relying on one style."
                ),
                high_dims=[],   # no defining pattern — required by design
                low_dims=[],
                weights={},
                strategy=(
                    "This learner has a Balanced cognitive profile — no single dominant dimension. "
                    "Adapt your teaching style dynamically based on what the conversation reveals. "
                    "Offer multiple framings of the same concept (visual, narrative, logical, procedural) "
                    "and let them signal which resonates. "
                    "Monitor their language — if they ask 'why does this work?', go deeper. "
                    "If they ask 'how do I do this?', go procedural. "
                    "Avoid locking into a single register. "
                    "Good formats: offer choices ('want the story version or the formula version?'), "
                    "multi-modal explanations, flexible pacing."
                ),
                min_score_gate=0.0,   # no gate — balanced is always eligible as fallback
            ),

        }
