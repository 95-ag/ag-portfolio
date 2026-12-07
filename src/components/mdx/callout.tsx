interface CalloutProps {
  children: React.ReactNode;
  title?: string;
}

export function Callout({ children, title }: CalloutProps) {
  return (
    <aside
      role="note"
      className="my-[var(--spacing-xl)] border-l-[2px] border-l-[var(--accent)] bg-[var(--surface-elevated)] p-[var(--spacing-lg)]"
    >
      {title && (
        <p className="callout-title mb-[var(--spacing-sm)] text-[var(--accent)]">
          {title}
        </p>
      )}
      <div className="body-emphasis text-[var(--ink)]">{children}</div>
    </aside>
  );
}
