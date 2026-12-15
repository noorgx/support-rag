import ChatWidget from "@/components/ChatWidget";

const topics = [
  ["Account & security", "Two-factor authentication, passwords, tokens, SSH keys"],
  ["Issues", "Create, import, export, confidential issues, due dates"],
  ["Merge requests", "Approvals, conflicts, squash, auto-merge, reviews"],
  ["Branches", "Protected branches, default branch, strategies"],
  ["CI/CD", "Your first pipeline, complex pipelines"],
  ["Members", "Project access, sharing with groups"],
];

export default function Page() {
  return (
    <main className="min-h-screen">
      <header className="border-b border-zinc-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <span className="font-semibold">Help center</span>
          <span className="text-sm text-zinc-500">Showcase demo on GitLab docs (CC BY-SA 4.0)</span>
        </div>
      </header>
      <section className="mx-auto max-w-5xl px-6 py-10">
        <h1 className="text-2xl font-semibold">How can we help?</h1>
        <p className="mt-1 text-zinc-600">Browse topics or ask the assistant. It answers from these pages, cites them, and hands you to a person when it can&apos;t.</p>
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {topics.map(([t, d]) => (
            <div key={t} className="rounded-lg border border-zinc-200 bg-white p-5 shadow-sm">
              <div className="font-medium">{t}</div>
              <div className="mt-1 text-sm text-zinc-600">{d}</div>
            </div>
          ))}
        </div>
      </section>
      <ChatWidget />
    </main>
  );
}
