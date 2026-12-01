import type { Metadata } from "next";
import { TelaTimes } from "@/components/telas/times";

export const metadata: Metadata = { title: "Times" };

export default function TimesPage() {
  return <TelaTimes />;
}
