// routes/(educator)/index.tsx — Educator route group landing page.

import {
  CurriculumCompare,
  SubjectCardGrid,
  type SubjectCardData,
} from "@cianfhoghlaim/a2ui";
import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";

export const Route = createFileRoute("/educator/" as never)({
  component: EducatorLandingPage,
});

const NCCA_LC_SUBJECTS: SubjectCardData[] = [
  {
    slug: "chemistry",
    display_name: "Chemistry",
    display_name_ga: "Ceimic",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-CHEM-LO",
    lo_codes_count: 45,
    past_papers_count: 12,
    marking_schemes_count: 12,
    colour: "#1e80c6",
  },
  {
    slug: "mathematics",
    display_name: "Mathematics",
    display_name_ga: "Matamaitic",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-MATH-LO",
    lo_codes_count: 52,
    past_papers_count: 12,
    marking_schemes_count: 12,
    colour: "#cc9966",
  },
  {
    slug: "gaeilge",
    display_name: "Gaeilge",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-GAEL-LO",
    lo_codes_count: 38,
    past_papers_count: 10,
    marking_schemes_count: 10,
    colour: "#28955e",
  },
  {
    slug: "english",
    display_name: "English",
    display_name_ga: "Béarla",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-ENGL-LO",
    lo_codes_count: 35,
    past_papers_count: 12,
    marking_schemes_count: 12,
    colour: "#5a4fcf",
  },
  {
    slug: "geography",
    display_name: "Geography",
    display_name_ga: "Tíreolaíocht",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-GEOG-LO",
    lo_codes_count: 40,
    past_papers_count: 12,
    marking_schemes_count: 12,
    colour: "#1e80c6",
  },
  {
    slug: "computer_science",
    display_name: "Computer Science",
    display_name_ga: "Ríomheolaíocht",
    stage: "lc",
    jurisdiction: "ireland",
    ncca_code: "LC-COMP-LO",
    lo_codes_count: 42,
    past_papers_count: 8,
    marking_schemes_count: 8,
    colour: "#5a4fcf",
  },
];

function EducatorLandingPage(): React.ReactElement {
  const [selectedSubject, setSelectedSubject] =
    React.useState<SubjectCardData | null>(null);

  return (
    <section className="space-y-6">
      <header>
        <h2 className="text-2xl font-bold text-slate-900">
          Educator — NCCA & Cross-Jurisdiction Syllabus Intelligence
        </h2>
        <p className="mt-2 text-slate-600">
          Explore NCCA Leaving Certificate learning outcomes, NCCE row × column
          learning graphs, and cross-jurisdiction equivalencies across Ireland,
          England, Scotland, Wales, Northern Ireland, and the Crown Dependencies.
        </p>
      </header>

      <SubjectCardGrid
        subjects={NCCA_LC_SUBJECTS}
        onSelect={(subject) => {
          setSelectedSubject(subject);
        }}
      />

      <CurriculumCompare
        componentId="educator-compare"
        title={
          selectedSubject
            ? `Cross-Jurisdiction Alignment: ${selectedSubject.display_name ?? selectedSubject.slug}`
            : "Cross-Jurisdiction Alignment: Computer Science (NCCA vs NCCE)"
        }
        items={[
          {
            title: selectedSubject
              ? `Ireland NCCA Senior Cycle — ${selectedSubject.display_name ?? selectedSubject.slug}`
              : "Ireland NCCA Leaving Certificate Computer Science",
            nation: "Ireland",
            level: "Senior Cycle (HL/OL)",
            subject: selectedSubject?.display_name ?? "Computer Science",
            learningOutcomes: [
              "LO 1.1: Computational thinking, abstraction & algorithmic complexity",
              "LO 2.4: Data modelling, ethics, and real-world simulation",
              "LO 3.2: Applied practical coursework project (30% SEC weighting)",
            ],
          },
          {
            title: selectedSubject
              ? `UK / Wales / SQA Equivalent — ${selectedSubject.display_name ?? selectedSubject.slug}`
              : "England GCE A-Level & NCCE Key Stage 5 Computing",
            nation: "England",
            level: "GCE A-Level / KS5",
            subject: selectedSubject?.display_name ?? "Computer Science",
            learningOutcomes: [
              "AO1: Demonstrate knowledge of fundamental computing principles",
              "AO2: Apply computational concepts to problem decomposition",
              "AO3: Design, program, and evaluate software systems (NEA 20%)",
            ],
          },
        ]}
        similarities={[
          "Shared emphasis on algorithmic decomposition and Python data structures",
          "Substantial practical programming coursework component",
        ]}
        differences={[
          "NCCA embeds 4 Applied Learning Tasks (ALTs) collaboratively across 2 years",
          "A-Level separates Paper 1 on-screen programming from Paper 2 theory",
        ]}
      />
    </section>
  );
}

export default EducatorLandingPage;
