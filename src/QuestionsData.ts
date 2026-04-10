export const questions = [
  {
    question_id: "1",
    id: 1,
    dimension: "Analytical Reasoning",
    type: "mcq",
    question_text: "What is the next number in this sequence?",
    question_sub_text: " 3, 9, 27, 81 __",
    options: [
      { id: 1, content: "108" },
      { id: 2, content: "162" },
      { id: 3, content: "243" },
      { id: 4, content: "324" },
    ],
    correct_answer: 3,
    user_answer: 2,
    time_taken_in_seconds: 7,
  },
  {
    id: 2,
    dimension: "Working Memory",
    type: "text",
    question_text: " Type them in the same order",
    question_sub_text: "7 2 9 4 6",

    correct_answer: "7 2 9 4 6",
    user_answer: "",
    time_taken_in_seconds: "",
  },
  {
    id: 1,
    dimension: "Analytical Reasoning",
    type: "mcq",
    question_text: "What is the next number in this sequence? 3 , 9, 27, 81 __",
    options: ["108", "162", "243", "324"],
    correct_answer: "13",
    user_answer: "14",
  },
];
