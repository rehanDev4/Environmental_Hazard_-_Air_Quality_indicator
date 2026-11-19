import { createContext, useContext, useState, type ReactNode } from "react";
import type { AqiStandardId } from "@/types";

const AqiStandardContext = createContext<{
  standard: AqiStandardId;
  setStandard: (s: AqiStandardId) => void;
} | null>(null);

export function AqiStandardProvider({ children }: { children: ReactNode }) {
  const [standard, setStandard] = useState<AqiStandardId>(() => {
    return (localStorage.getItem("eh_aqi_standard") as AqiStandardId) || "us_epa_2024";
  });

  const update = (s: AqiStandardId) => {
    setStandard(s);
    localStorage.setItem("eh_aqi_standard", s);
  };

  return (
    <AqiStandardContext.Provider value={{ standard, setStandard: update }}>{children}</AqiStandardContext.Provider>
  );
}

export function useAqiStandard() {
  const ctx = useContext(AqiStandardContext);
  if (!ctx) throw new Error("useAqiStandard requires provider");
  return ctx;
}
