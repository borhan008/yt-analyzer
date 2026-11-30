export function ChannelAvatar({ src, title, size = 48 }: { src: string | null; title: string; size?: number }) {
  return src ? (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={src} alt="" width={size} height={size} referrerPolicy="no-referrer"
      className="shrink-0 rounded-full border border-line object-cover" style={{ width: size, height: size }} />
  ) : (
    <div className="grid shrink-0 place-items-center rounded-full bg-surface-2 font-semibold text-muted" style={{ width: size, height: size }}>
      {title.charAt(0)}
    </div>
  );
}
