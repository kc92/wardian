/**
 * Landing Page - Open-source, self-hosted AI game moderation
 *
 * Sections:
 * - Hero with CTA
 * - Supported Platforms
 * - Features
 * - How It Works
 * - Footer
 */

import { Link } from 'react-router-dom';

const GITHUB_URL = 'https://github.com/kc92/wardian';

const platforms = ['Minecraft', 'Rust', "Garry's Mod", 'FiveM', 'Project Zomboid'];

const features = [
  {
    title: 'Real-time AI moderation',
    description:
      'Chat messages are analyzed by Claude in real time, with a pre-filter that keeps API costs down.',
  },
  {
    title: 'Explainable decisions',
    description:
      'Every action comes with the reasoning behind it — no black-box bans.',
  },
  {
    title: 'Human review queue',
    description:
      'Severe or low-confidence actions are flagged for a moderator to approve, reject, or customize.',
  },
  {
    title: 'RAG knowledge base',
    description:
      'Server-specific policies are embedded with pgvector so moderation reflects your own rules.',
  },
  {
    title: 'Multi-game plugins',
    description:
      'Drop-in integrations for Minecraft, Rust, Garry\'s Mod, FiveM, and Project Zomboid over a shared WebSocket.',
  },
  {
    title: 'Own your data',
    description:
      'Self-host the whole stack — FastAPI, PostgreSQL, and Redis — behind your own infrastructure.',
  },
];

const steps = [
  {
    step: '1',
    title: 'Self-host the backend',
    description: 'Run the FastAPI service with PostgreSQL and Redis via Docker Compose.',
  },
  {
    step: '2',
    title: 'Install a game plugin',
    description: 'Add the plugin for your game and point it at your backend with an API key.',
  },
  {
    step: '3',
    title: 'Moderate from the dashboard',
    description: 'Watch live decisions, tune policies, and review flagged actions in the web UI.',
  },
];

const Landing = () => {
  return (
    <div className="min-h-screen bg-white text-gray-900">
      {/* Hero */}
      <section className="px-6 py-24 text-center bg-gradient-to-b from-gray-50 to-white">
        <span className="inline-block mb-4 px-3 py-1 text-sm font-medium rounded-full bg-gray-900 text-white">
          Open source &amp; self-hosted
        </span>
        <h1 className="text-4xl md:text-6xl font-bold mb-6">Wardian</h1>
        <p className="text-xl md:text-2xl text-gray-600 max-w-2xl mx-auto mb-4">
          AI-powered moderation for game communities — transparent, self-hosted, and free.
        </p>
        <p className="text-gray-500 max-w-xl mx-auto mb-10">
          The Wardians protecting your community.
        </p>
        <div className="flex flex-wrap items-center justify-center gap-4">
          <Link
            to="/signup"
            className="px-6 py-3 rounded-lg bg-gray-900 text-white font-semibold hover:bg-gray-700 transition"
          >
            Get started
          </Link>
          <a
            href={GITHUB_URL}
            className="px-6 py-3 rounded-lg border border-gray-300 font-semibold hover:bg-gray-50 transition"
          >
            View on GitHub
          </a>
          <Link to="/login" className="px-6 py-3 font-semibold text-gray-600 hover:text-gray-900 transition">
            Sign in
          </Link>
        </div>
      </section>

      {/* Supported platforms */}
      <section className="px-6 py-12 border-t border-gray-100">
        <p className="text-center text-sm uppercase tracking-wide text-gray-400 mb-6">
          Supported platforms
        </p>
        <div className="flex flex-wrap items-center justify-center gap-3">
          {platforms.map((name) => (
            <span
              key={name}
              className="px-4 py-2 rounded-full bg-gray-100 text-gray-700 text-sm font-medium"
            >
              {name}
            </span>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="px-6 py-20 bg-gray-50">
        <h2 className="text-3xl font-bold text-center mb-12">What it does</h2>
        <div className="grid gap-8 md:grid-cols-2 lg:grid-cols-3 max-w-5xl mx-auto">
          {features.map((f) => (
            <div key={f.title} className="p-6 rounded-xl bg-white border border-gray-100">
              <h3 className="text-lg font-semibold mb-2">{f.title}</h3>
              <p className="text-gray-600">{f.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section className="px-6 py-20">
        <h2 className="text-3xl font-bold text-center mb-12">How it works</h2>
        <div className="grid gap-8 md:grid-cols-3 max-w-4xl mx-auto">
          {steps.map((s) => (
            <div key={s.step} className="text-center">
              <div className="w-12 h-12 mx-auto mb-4 rounded-full bg-gray-900 text-white flex items-center justify-center font-bold">
                {s.step}
              </div>
              <h3 className="text-lg font-semibold mb-2">{s.title}</h3>
              <p className="text-gray-600">{s.description}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 py-20 bg-gray-900 text-white text-center">
        <h2 className="text-3xl font-bold mb-4">Run it yourself</h2>
        <p className="text-gray-300 max-w-xl mx-auto mb-8">
          Wardian is MIT-licensed and free to self-host. Clone the repo, follow the setup guide, and
          you are moderating in minutes.
        </p>
        <a
          href={GITHUB_URL}
          className="inline-block px-6 py-3 rounded-lg bg-white text-gray-900 font-semibold hover:bg-gray-100 transition"
        >
          Get the code
        </a>
      </section>

      {/* Footer */}
      <footer className="px-6 py-10 border-t border-gray-100 text-center text-gray-500 text-sm">
        <p>
          Wardian — open-source AI game moderation ·{' '}
          <a href={GITHUB_URL} className="hover:text-gray-900 transition">
            GitHub
          </a>
        </p>
        <p className="mt-2">MIT Licensed</p>
      </footer>
    </div>
  );
};

export default Landing;
