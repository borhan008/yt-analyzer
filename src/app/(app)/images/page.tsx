import { ImageIcon } from "lucide-react";
import { ComingSoon } from "@/components/coming-soon";

export default function Page() {
  return <ComingSoon title="Image studio" icon={ImageIcon} text="Generate thumbnails and post images with free models that don't add a watermark, with automatic fallback between providers." />;
}
