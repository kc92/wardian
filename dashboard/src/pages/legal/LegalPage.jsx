/**
 * Generic Legal Page Component
 * Displays legal documents with proper formatting and navigation
 */

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';

const LegalPage = ({ title, markdownPath, lastUpdated }) => {
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Fetch markdown content
    fetch(markdownPath)
      .then(response => {
        if (!response.ok) {
          throw new Error('Failed to load document');
        }
        return response.text();
      })
      .then(text => {
        setContent(text);
        setLoading(false);
      })
      .catch(err => {
        setError(err.message);
        setLoading(false);
      });
  }, [markdownPath]);

  // Auto-scroll to hash on load
  useEffect(() => {
    if (content && window.location.hash) {
      const id = window.location.hash.substring(1);
      const element = document.getElementById(id);
      if (element) {
        setTimeout(() => {
          element.scrollIntoView({ behavior: 'smooth' });
        }, 100);
      }
    }
  }, [content]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-gray-600">Loading...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-900 mb-4">Error Loading Document</h1>
          <p className="text-gray-600 mb-6">{error}</p>
          <Link to="/" className="text-grass-600 hover:text-grass-700 font-medium">
            Return to Home
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <Link to="/" className="text-grass-600 hover:text-grass-700 text-sm font-medium mb-4 inline-block">
            ← Back to Home
          </Link>
          <h1 className="text-3xl font-bold text-gray-900">{title}</h1>
          {lastUpdated && (
            <p className="text-sm text-gray-500 mt-2">
              Last Updated: {lastUpdated}
            </p>
          )}
        </div>
      </header>

      {/* Content */}
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="bg-white shadow-sm rounded-lg border border-gray-200 p-8 sm:p-12">
          <article className="prose prose-grass max-w-none">
            <ReactMarkdown
              components={{
                // Style headings
                h1: ({ children }) => (
                  <h1 className="text-3xl font-bold text-gray-900 mb-6 mt-8 first:mt-0">
                    {children}
                  </h1>
                ),
                h2: ({ children }) => {
                  // Generate ID from heading text for anchor links
                  const id = children?.toString().toLowerCase().replace(/[^\w\s-]/g, '').replace(/\s+/g, '-');
                  return (
                    <h2 id={id} className="text-2xl font-bold text-gray-900 mb-4 mt-8 scroll-mt-24">
                      {children}
                    </h2>
                  );
                },
                h3: ({ children }) => {
                  const id = children?.toString().toLowerCase().replace(/[^\w\s-]/g, '').replace(/\s+/g, '-');
                  return (
                    <h3 id={id} className="text-xl font-semibold text-gray-900 mb-3 mt-6 scroll-mt-24">
                      {children}
                    </h3>
                  );
                },
                // Style paragraphs
                p: ({ children }) => (
                  <p className="text-gray-700 leading-relaxed mb-4">
                    {children}
                  </p>
                ),
                // Style lists
                ul: ({ children }) => (
                  <ul className="list-disc list-inside space-y-2 mb-4 text-gray-700">
                    {children}
                  </ul>
                ),
                ol: ({ children }) => (
                  <ol className="list-decimal list-inside space-y-2 mb-4 text-gray-700">
                    {children}
                  </ol>
                ),
                li: ({ children }) => (
                  <li className="ml-4">
                    {children}
                  </li>
                ),
                // Style links
                a: ({ href, children }) => (
                  <a
                    href={href}
                    className="text-grass-600 hover:text-grass-700 underline"
                    target={href?.startsWith('http') ? '_blank' : undefined}
                    rel={href?.startsWith('http') ? 'noopener noreferrer' : undefined}
                  >
                    {children}
                  </a>
                ),
                // Style strong/bold
                strong: ({ children }) => (
                  <strong className="font-semibold text-gray-900">
                    {children}
                  </strong>
                ),
                // Style code blocks
                code: ({ inline, children }) =>
                  inline ? (
                    <code className="bg-gray-100 text-grass-700 px-1.5 py-0.5 rounded text-sm font-mono">
                      {children}
                    </code>
                  ) : (
                    <code className="block bg-gray-100 text-gray-800 p-4 rounded text-sm font-mono overflow-x-auto">
                      {children}
                    </code>
                  ),
                // Style blockquotes
                blockquote: ({ children }) => (
                  <blockquote className="border-l-4 border-grass-500 pl-4 italic text-gray-700 my-4">
                    {children}
                  </blockquote>
                ),
                // Style tables
                table: ({ children }) => (
                  <div className="overflow-x-auto my-6">
                    <table className="min-w-full divide-y divide-gray-300 border border-gray-300">
                      {children}
                    </table>
                  </div>
                ),
                thead: ({ children }) => (
                  <thead className="bg-gray-50">
                    {children}
                  </thead>
                ),
                tbody: ({ children }) => (
                  <tbody className="bg-white divide-y divide-gray-200">
                    {children}
                  </tbody>
                ),
                tr: ({ children }) => (
                  <tr>
                    {children}
                  </tr>
                ),
                th: ({ children }) => (
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-900 uppercase tracking-wider">
                    {children}
                  </th>
                ),
                td: ({ children }) => (
                  <td className="px-4 py-3 text-sm text-gray-700">
                    {children}
                  </td>
                ),
                // Style horizontal rules
                hr: () => (
                  <hr className="my-8 border-t border-gray-300" />
                ),
              }}
            >
              {content}
            </ReactMarkdown>
          </article>
        </div>

        {/* Footer Links */}
        <div className="mt-12 text-center text-sm text-gray-600 space-y-2">
          <div className="space-x-6">
            <Link to="/terms" className="hover:text-grass-600">Terms of Service</Link>
            <Link to="/privacy" className="hover:text-grass-600">Privacy Policy</Link>
            <Link to="/cookie-policy" className="hover:text-grass-600">Cookie Policy</Link>
            <Link to="/dpa" className="hover:text-grass-600">Data Processing Agreement</Link>
            <Link to="/acceptable-use" className="hover:text-grass-600">Acceptable Use Policy</Link>
          </div>
          <div className="mt-4">
            <a href="https://github.com/kc92/wardian" className="hover:text-grass-600" target="_blank" rel="noopener noreferrer">
              Questions? Open an issue on GitHub
            </a>
          </div>
        </div>
      </main>
    </div>
  );
};

export default LegalPage;
