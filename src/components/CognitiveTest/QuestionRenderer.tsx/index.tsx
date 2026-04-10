/* eslint-disable @typescript-eslint/no-explicit-any */
import React from "react";
import GridQuestionRenderer from "./GridQuestions";

// Dummy icons/images (replace with your actual image paths or icons)
const appleImg =
  "https://png.pngtree.com/png-vector/20210522/ourmid/pngtree-apple-is-naturally-thirsty-and-healthy-png-image_3323218.jpg";
const chairImg =
  "https://png.pngtree.com/png-vector/20240903/ourlarge/pngtree-a-chair-on-transparent-background-png-image_13737075.png";
const cloudImg =
  "https://static.vecteezy.com/system/resources/thumbnails/038/143/521/small_2x/ai-generated-realistic-cloud-cut-out-cloud-on-transparent-background-png.png";
const riverImg =
  "https://images.pexels.com/photos/14942582/pexels-photo-14942582.jpeg";
const BrickImg =
  "https://png.pngtree.com/png-clipart/20190920/original/pngtree-yellow-gold-brick-png-image_4638270.jpg";

const upKey =
  "https://p1.hiclipart.com/preview/551/863/719/keyboard-buttons-up-arrow-keyboard-key-thumbnail.jpg";
const DownKey =
  "https://p1.hiclipart.com/preview/223/889/317/keyboard-buttons-arrow-down-key-thumbnail.jpg";
const leftKey =
  "https://p1.hiclipart.com/preview/1010/536/963/keyboard-buttons-white-left-arrow-computer-keyboard-key-illustration-thumbnail.jpg";
const rightKey =
  "https://p1.hiclipart.com/preview/846/896/924/keyboard-buttons-right-arrow-illustration-thumbnail.jpg";

type Props = {
  data: any;
  selected: string | null;
  onSelect: (val: string) => void;
};

const QuestionRenderer: React.FC<Props> = ({ data, selected, onSelect }) => {
  if (data.type === "mcq") {
    if (
      data.questionId == 35 ||
      data.questionId == 37 ||
      data.questionId == 40
    ) {
      return (
        <GridQuestionRenderer
          data={data}
          selected={selected}
          onSelect={onSelect}
        />
      );
    }

    if (data.questionId === 35) {
      const sequence = [
        "red",
        "blue",
        "green",
        "yellow",
        "red",
        "green",
        "blue",
        "red",
      ];

      return (
        <>
         
          <h2 className="text-3xl mt-8 font-semibold text-center text-black">
            After seeing the sequence of coloured dots below, which colour
            appeared most?
          </h2>

          {/* Sequence shown as coloured circles */}
          <div className="flex flex-wrap justify-center gap-4 mt-8">
            {sequence.map((color, idx) => (
              <div
                key={idx}
                className="w-10 h-10 rounded-full border shadow"
                style={{ backgroundColor: color }}
                aria-label={color}
              />
            ))}
          </div>

          {/* Options */}
          <div className="grid grid-cols-2 py-8 gap-10">
            {data.options?.map((option: any) => (
              <button
                key={option.id}
                onClick={() => onSelect(option.id)}
                className={`gradient-border backdrop-blur rounded-lg text-xl px-4 py-6 text-center ${
                  selected === option.id
                    ? "bg-[#7074f8] text-white"
                    : "bg-gradient-to-b from-[#f7f8ff] to-[#e7e8ef] text-black border-2 border-white"
                }`}
              >
                {option.content}
              </button>
            ))}
          </div>
        </>
      );
    }
    return (
      <>
        <h2 className="text-3xl mt-8 font-semibold  text-center text-black">
          {data.question_text}
        </h2>
        {data.question_sub_text && (
          <h3
            style={{
              background:
                "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}
            className="font-bold text-center text-3xl mt-4"
          >
            {data.question_sub_text}
          </h3>
        )}

        <div className="grid grid-cols-2 py-8 gap-10">
          {data.options?.map((option: any) => (
            <button
              key={option.id}
              onClick={() => onSelect(option.id)}
              className={`gradient-border backdrop-blur rounded-lg  text-xl px-4 py-6 text-center ${
                selected === option.id
                  ? "bg-[#7074f8] text-white "
                  : "bg-gradient-to-b from-[#f7f8ff] to-[#e7e8ef] text-black border-2 border-white"
              }`}
            >
              {option.content}
            </button>
          ))}
        </div>
      </>
    );
  }

  if (data.type === "text") {
    if (data.questionId == 14) {
      return (
        <GridQuestionRenderer
          data={data}
          selected={selected}
          onSelect={onSelect}
        />
      );
    }
    // Condition 1: Working Memory question with Apple/Chair/Cloud/River/Gold images
    if (data.questionId == 13) {
      return (
        <>
          <h2 className="text-4xl mt-8 font-semibold text-center text-black">
            {data.question_text}
          </h2>

          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 py-8">
            <img
              src={appleImg}
              alt="Apple"
              className="rounded-lg w-[100px] h-[100px]"
            />
            <img
              src={chairImg}
              alt="Chair"
              className="rounded-lg  w-[100px] h-[100px]"
            />
            <img
              src={cloudImg}
              alt="Cloud"
              className="rounded-lg  w-[100px] h-[100px]"
            />
            <img
              src={riverImg}
              alt="River"
              className="rounded-lg  w-[100px] h-[100px]"
            />
            <img
              src={BrickImg}
              alt="Gold"
              className="rounded-lg  w-[100px] h-[100px]"
            />
          </div>

          <input
            type="text"
            value={selected || ""}
            onChange={(e) => onSelect(e.target.value)}
            className="w-full border rounded-lg px-4 py-2 text-black"
            placeholder="Type your answer"
          />
        </>
      );
    }

    // Condition 2: Another image-based text question (example: faces & emotions)
    if (data.questionId === 15) {
      return (
        <>
          <h2 className="text-4xl mt-8 font-semibold text-center text-black">
            {data.question_text}
          </h2>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 py-8 w-fit text-center mx-auto">
            <img
              src={upKey}
              alt="Face"
              className="rounded-lg  w-[200px] h-[100px]"
            />
            <img
              src={DownKey}
              alt="Smile"
              className="rounded-lg  w-[200px] h-[100px]"
            />
            <img
              src={rightKey}
              alt="Face"
              className="rounded-lg  w-[200px] h-[100px]"
            />
            <img
              src={leftKey}
              alt="Smile"
              className="rounded-lg  w-[200px] h-[100px]"
            />
          </div>

          <input
            type="text"
            value={selected || ""}
            onChange={(e) => onSelect(e.target.value)}
            className="w-full border rounded-lg px-4 py-2 text-black"
            placeholder="Type your answer"
          />
        </>
      );
    }

    return (
      <>
        <h2 className="text-4xl mt-8 font-semibold  text-center text-black">
          {data.question_text}
        </h2>
        {data.question_sub_text && (
          <h3
            style={{
              background:
                "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}
            className="font-bold text-center text-3xl mt-4"
          >
            {data.question_sub_text}
          </h3>
        )}
        <input
          type="text"
          value={selected || ""}
          onChange={(e) => onSelect(e.target.value)}
          className="w-full border rounded-lg px-4 py-2 text-black"
        />
      </>
    );
  }

  return <div>Unknown question type</div>;
};

export default QuestionRenderer;
