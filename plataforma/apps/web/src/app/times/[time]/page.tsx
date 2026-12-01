import { TelaTime } from "@/components/telas/time";

export default async function TimePage({ params }: { params: Promise<{ time: string }> }) {
  const { time } = await params;
  return <TelaTime timeId={time} />;
}
