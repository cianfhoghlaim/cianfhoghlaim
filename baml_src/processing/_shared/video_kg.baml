// video_kg.baml — YouTube Video Knowledge-Graph Extraction Pipeline
//
// Powers `cocoindex_flows/knowledge_graph/youtube_kg_embedding.py`, emitting:
//   1. `KnowledgeTriple[]` (`ExtractVideoKnowledgeTriple`)
//   2. `ConceptChain` (`ExtractConceptChain`)
//   3. `VisualSequence` (`ExtractFrameSequence`)
//
// All vision/text model routing resolves through `MODEL_REGISTRY` and `baml_src/clients.baml`.

enum KnowledgeTripleKind {
  Concept
  Definition
  Example
  Formula
  VisualSequence
}

class KnowledgeTriple {
  subject string @description("Subject of the triple (e.g. 'matrix multiplication', 'Bayes theorem', 'asyncio.gather').")
  verb string @description("Relationship predicate (e.g. 'is defined as', 'has property', 'is a prerequisite for', 'is visualised by').")
  object string @description("Object of the triple (e.g. 'a linear transformation over a vector space', 'P(A|B) = P(B|A)P(A)/P(B)').")
  triple_kind KnowledgeTripleKind @description("Typed knowledge category of the triple.")
  confidence float @description("Calibrated extraction confidence in [0.0, 1.0].")
  source_frame_idx int? @description("1-based frame index if grounded in a visual frame caption; null if transcript-only.")
  source_segment_idx int? @description("1-based transcript segment index if grounded in audio transcript; null if frame-only.")
}

class ConceptChain {
  triples KnowledgeTriple[] @description("Ordered prerequisite chain of triples from foundational to advanced.")
  chain_summary string @description("1-2 sentence synthesis of the pedagogical progression.")
  prerequisites string[] @description("Assumed prior knowledge topics (e.g. 'vector spaces', 'conditional probability').")
  target_audience string @description("Inferred learner audience (e.g. 'Leaving Certificate students', 'undergraduate STEM').")
}

class VisualScene {
  frame_idx int @description("1-based sampled frame index.")
  t_start_s float @description("Start timestamp in seconds from video start.")
  t_end_s float @description("End timestamp in seconds for the sampled frame window.")
  caption string @description("Dense visual caption emitted by the Gemma 4 Vision captioner (256-token frame absorption).")
  has_diagram bool @description("True if the frame contains a diagram, whiteboard sketch, or figure.")
  has_formula bool @description("True if the frame displays a mathematical or chemical formula.")
  has_code bool @description("True if the frame displays source code or terminal output.")
  diagram_points string[] @description("Spatial pointing targets or bounding labels when `has_diagram` is true.")
}

class VisualSequence {
  video_id string @description("YouTube or lecture video identifier.")
  fps_sampled float @description("Sampled frames-per-second rate (e.g. 0.1 for 1 frame per 10s).")
  scenes VisualScene[] @description("Chronologically ordered visual scenes (`t_start_s` ascending).")
  sequence_summary string @description("1-2 sentence summary of the visual pedagogical progression across the video.")
}

function ExtractVideoKnowledgeTriple(
  video_id: string,
  transcript: string,
  frame_captions: string[]
) -> KnowledgeTriple[] {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are a multimodal educational knowledge-graph extractor.
    Fuse the WhisperX-aligned audio `transcript` and per-frame `frame_captions` for video `{{ video_id }}` into atomic, high-precision `KnowledgeTriple` records (`Concept`, `Definition`, `Example`, `Formula`, `VisualSequence`), recording `source_frame_idx` and/or `source_segment_idx` provenance.

    Transcript:
    {{ transcript }}

    Frame captions:
    {{ frame_captions }}

    {{ ctx.output_format }}
  "#
}

function ExtractConceptChain(
  triples: KnowledgeTriple[],
  video_id: string
) -> ConceptChain {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    Order the extracted `KnowledgeTriple` records for video `{{ video_id }}` into a pedagogical `ConceptChain` progressing from foundational definitions to advanced applications, identifying assumed `prerequisites` and `target_audience`.

    Triples:
    {{ triples }}

    {{ ctx.output_format }}
  "#
}

function ExtractFrameSequence(
  video_id: string,
  frame_paths: string[],
  fps_sampled: float
) -> VisualSequence {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    Synthesize a chronological `VisualSequence` timeline for video `{{ video_id }}` sampled at `{{ fps_sampled }}` FPS across the provided frame descriptors/paths, flagging diagrams, mathematical formulas, source code, and spatial diagram points.

    Frame paths / captions:
    {{ frame_paths }}

    {{ ctx.output_format }}
  "#
}
