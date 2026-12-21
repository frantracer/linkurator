'use client';

import React, {useEffect, useState} from "react";
import FullScreenSpinner from "./FullScreenSpinner";

type ClientOnlyProps = {
  children: React.ReactNode;
};

const ClientOnly = ({children}: ClientOnlyProps) => {
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return <FullScreenSpinner/>;
  }

  return <>{children}</>;
};

export default ClientOnly;
