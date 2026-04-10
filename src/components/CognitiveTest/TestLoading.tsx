import TypewriterRotator from "./LoadingText";


const TestLoading = () => {
  return (
    <div className="w-full mt-12 text-center space-y-6">
    <h2   style={{
           
              background:
                "linear-gradient(to right, #C04096 0%, #B845A8 24%, #B247B2 39%, #AF49B9 45%, #AC4BBF 51%, #9358F3 100%)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }} className="text-5xl font-bold">Congratulations</h2>
    <p className="text-2xl">You have successfully completed the cognitive test</p>
    <div className="flex items-center mt-6 justify-center">
      <div className="w-24 h-24 border-4 border-gray-300 rounded-full border-t-purple-500 animate-spin" />
    </div>
 
  <TypewriterRotator
    phrases={[
      "Generating your cognitive profile",
      "Analysing your brain",
      "Crunching your results"
    ]}
  />

  </div>
  );
};

export default TestLoading;
