from typing import List, Optional, Tuple
from pydantic import BaseModel, Field


class SubTask(BaseModel):
    title: str = Field(description="Clear, actionable subtask title")
    estimated_hours: float = Field(description="Estimated time in hours", default=1.0)


class TaskDecompositionResult(BaseModel):
    is_complex: bool = Field(description="Is the task complex and needs splitting?")
    reasoning: str = Field(description="Short reason for the decision")
    subtasks: List[SubTask] = Field(description="List of subtasks")


# Each template: (type name, keywords, steps with estimated hours)
# Order matters: the first matching template wins, so keep specific ones first.
TEMPLATES: List[Tuple[str, List[str], List[Tuple[str, float]]]] = [
    (
        "Programming",
        ["برمجة", "برنامج", "كود", "programming", "code"],
        [
            ("Understand the program requirements", 1.0),
            ("Analyze the problem and design the algorithm", 1.5),
            ("Write the code", 3.0),
            ("Run the program and test different cases", 1.5),
            ("Debug errors and verify the final output", 1.0),
        ],
    ),
    (
        "Exam",
        ["اختبار", "امتحان", "midterm", "final exam"],
        [
            ("Identify the exam topics", 0.5),
            ("Review lectures and summarize key points", 2.0),
            ("Solve previous exam questions", 2.0),
            ("Review mistakes and difficult topics", 1.5),
            ("Final revision before the exam", 1.0),
        ],
    ),
    (
        "Study",
        ["مذاكرة", "مراجعة", "study"],
        [
            ("Identify the study topics", 0.5),
            ("Read the main lecture notes", 2.0),
            ("Summarize the important points", 1.5),
            ("Solve practice questions", 1.5),
            ("Review the difficult topics", 1.0),
        ],
    ),
    (
        "Presentation",
        ["عرض تقديمي", "عرض", "presentation"],
        [
            ("Understand the presentation topic", 0.5),
            ("Research the topic", 2.0),
            ("Organize the main points", 1.0),
            ("Design the slides", 2.0),
            ("Add images and visuals", 1.0),
            ("Review the slides and practice the presentation", 1.5),
        ],
    ),
    (
        "Report",
        ["تقرير", "report"],
        [
            ("Understand the report requirements", 0.5),
            ("Gather information", 2.0),
            ("Write the introduction", 1.0),
            ("Write the main content", 3.0),
            ("Write the conclusion and references", 1.0),
            ("Format the report and proofread", 1.0),
        ],
    ),
    (
        "Homework",
        ["واجب", "تكليف", "homework", "assignment"],
        [
            ("Read the homework instructions", 0.5),
            ("Review the related lessons", 1.0),
            ("Solve the questions", 2.0),
            ("Check answers and correct mistakes", 1.0),
            ("Format and submit the homework", 0.5),
        ],
    ),
    (
        "Research",
        ["بحث", "research", "رسالة", "thesis"],
        [
            ("Choose the research topic and define objectives", 1.0),
            ("Find academic sources", 2.0),
            ("Collect and analyze findings", 2.5),
            ("Write the research content", 3.0),
            ("Add citations and references", 1.0),
            ("Review the final research", 1.0),
        ],
    ),
    (
        "Project",
        ["مشروع", "project", "نظام", "تطبيق", "تطوير", "تنفيذ", "system", "application", "development", "implementation"],
        [
            ("Define project objectives", 1.0),
            ("Gather requirements", 1.5),
            ("Design the project structure", 1.5),
            ("Implement the project", 4.0),
            ("Test the project and fix errors", 1.5),
            ("Prepare the final submission", 1.0),
        ],
    ),
    (
        "Analysis",
        ["تحليل", "analysis"],
        [
            ("Define the analysis objectives", 0.5),
            ("Collect relevant data", 1.5),
            ("Organize and examine the data", 1.5),
            ("Identify patterns and compare results", 1.5),
            ("Write conclusions and the analysis summary", 1.0),
        ],
    ),
]


def _find_template(full_text: str) -> Optional[Tuple[str, List[Tuple[str, float]]]]:
    for name, keywords, steps in TEMPLATES:
        if any(keyword in full_text for keyword in keywords):
            return name, steps
    return None


def decompose_academic_task(task_title: str, task_description: Optional[str] = "") -> TaskDecompositionResult:
    """
    Split academic tasks locally, without any API key.
    Picks a template based on the task type found in the title and description.
    """
    if not task_title or not task_title.strip():
        return TaskDecompositionResult(
            is_complex=False,
            reasoning="Error: the task title is empty or invalid.",
            subtasks=[],
        )

    full_text = f"{task_title} {task_description or ''}".lower()
    match = _find_template(full_text)

    if match is None:
        return TaskDecompositionResult(
            is_complex=False,
            reasoning="The task is simple and clear, so it does not need splitting.",
            subtasks=[],
        )

    name, steps = match
    return TaskDecompositionResult(
        is_complex=True,
        reasoning=f"Detected a «{name}» task and split it using the steps for that type.",
        subtasks=[SubTask(title=title, estimated_hours=hours) for title, hours in steps],
    )