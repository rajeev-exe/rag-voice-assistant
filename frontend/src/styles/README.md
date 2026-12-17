# Stage tokens
`tokens.css` owns theme colors, section colors, spacing, radii and motion timing.
Dark is the default; Stage resolves system preference or a local UI theme choice.
Use `--text-muted` for supporting text; faint colors are unsuitable for small body text.
Section colors have numeric tags so color is never the sole identifier.
Only opacity and transform transitions are permitted. Respect reduced motion.
System fonts are used until licensed self-hosted subsets are supplied.
