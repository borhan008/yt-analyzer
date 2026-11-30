import { Megaphone } from "lucide-react";
import { ComingSoon } from "@/components/coming-soon";

export default function Page() {
  return <ComingSoon title="Daily posts" icon={Megaphone} text="A fresh community post with a matching image, generated automatically every day, plus the full history." />;
}
