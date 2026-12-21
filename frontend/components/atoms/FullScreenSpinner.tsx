import React from "react";
import {Spinner} from "./Spinner";

const FullScreenSpinner = () => {
  return (
    <div className="flex items-center justify-center h-dvh w-dvw">
      <Spinner/>
    </div>
  );
};

export default FullScreenSpinner;
