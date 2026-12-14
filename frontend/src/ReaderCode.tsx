export function ReaderCode({
  className,
  children,
}: {
  className?: string;
  children?: React.ReactNode;
}) {
  const text = String(children).trimEnd();
  if (className === "language-mermaid") {
    const labels = new Map(
      [...text.matchAll(/(\w+)\[([^\]]+)\]/g)].map((m) => [m[1], m[2]]),
    );
    return (
      <span className="diagram">
        {text
          .split("\n")
          .filter((line) => line.includes("-->"))
          .map((line, i) => (
            <span key={i} className="flow">
              {line
                .trim()
                .split(/\s*-->\s*/)
                .map((part, j) => (
                  <span key={j}>
                    {j > 0 && " → "}
                    <b>{labels.get(part.split("[")[0]) || part}</b>
                  </span>
                ))}
            </span>
          ))}
      </span>
    );
  }
  if (className === "language-sh")
    return (
      <code>
        {text.split("\n").map((line, i) => (
          <span key={i}>
            <strong>{line.split(" ")[0]}</strong>
            {line.slice(line.split(" ")[0].length)}
            {"\n"}
          </span>
        ))}
      </code>
    );
  return <code>{children}</code>;
}
