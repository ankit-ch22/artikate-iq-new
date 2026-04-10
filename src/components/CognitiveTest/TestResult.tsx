/* eslint-disable @typescript-eslint/no-explicit-any */
import { Link } from "react-router-dom";
import BrainMap from "./BrainMap";

export const  TestResult = () => {
  return (
    <div className="flex flex-col items-center justify-center">
      {/* <h2
        style={{
          background:
            "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
          WebkitBackgroundClip: "text",
          WebkitTextFillColor: "transparent",
        }}
        className="text-3xl text-center font-semibold"
      >
        Your Brain Map is Ready
      </h2> */}
      <BrainMap  />
      <Link to={"/chat"} className="px-8 py-3 mt-8 text-white text-center text-xl font-normal rounded-xl box-shadow bg-gradient-to-r from-[#C889BD] to-[#656FFF] hover:scale-105 transition transform duration-200 disabled:opacity-50">
        Go To Dashboard
      </Link>
    </div>
  );
};
