import { CalendarDays } from "lucide-react";
import { ComingSoon } from "@/components/coming-soon";

export default function Page() {
  return <ComingSoon title="Weekly plan" icon={CalendarDays} text="A 7-video plan for the week, generated from your analysis. Regenerate the whole plan or swap single ideas." />;
}
