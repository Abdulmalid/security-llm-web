import { useState, useRef, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Loader2, Send, Zap, Shield, CheckCircle } from "lucide-react";

interface Source {
  title: string;
  source: string;
}

interface QueryResult {
  id: string;
  query: string;
  answer: string;
  sources: Source[];
  timestamp: Date;
  loading?: boolean;
  error?: string;
}

const API_BASE_URL = process.env.VITE_API_URL || "http://localhost:8000";

export default function Home() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<QueryResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [apiConnected, setApiConnected] = useState(false);
  const resultsEndRef = useRef<HTMLDivElement>(null);

  // Check API connection on mount
  useEffect(() => {
    const checkApi = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/health`);
        setApiConnected(response.ok);
      } catch (error) {
        console.warn("API not available:", error);
        setApiConnected(false);
      }
    };
    checkApi();
  }, []);

  const scrollToBottom = () => {
    resultsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [results]);

  const handleSubmitQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;

    const userQuery = query;
    setQuery("");
    setLoading(true);

    // Add loading state to results
    const loadingResult: QueryResult = {
      id: Date.now().toString(),
      query: userQuery,
      answer: "",
      sources: [],
      timestamp: new Date(),
      loading: true,
    };
    setResults((prev) => [...prev, loadingResult]);

    try {
      if (!apiConnected) {
        throw new Error("API server is not available. Please ensure the backend is running.");
      }

      const response = await fetch(`${API_BASE_URL}/api/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: userQuery }),
      });

      if (!response.ok) {
        throw new Error(`API error: ${response.statusText}`);
      }

      const data = await response.json();

      setResults((prev) =>
        prev.map((r) =>
          r.id === loadingResult.id
            ? {
                ...r,
                answer: data.answer,
                sources: data.sources,
                loading: false,
              }
            : r
        )
      );
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : "Unknown error occurred";
      console.error("Error submitting query:", error);
      setResults((prev) =>
        prev.map((r) =>
          r.id === loadingResult.id
            ? {
                ...r,
                answer: `Error: ${errorMessage}`,
                error: errorMessage,
                loading: false,
              }
            : r
        )
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-primary/20 rounded-lg">
              <Shield className="w-6 h-6 text-primary" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-foreground">Security LLM</h1>
              <p className="text-xs text-muted-foreground">Vulnerability Assessment & Web3 Auditing</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {apiConnected ? (
              <Badge variant="outline" className="border-green-500/50 text-green-400 bg-green-500/10">
                <span className="w-2 h-2 bg-green-400 rounded-full mr-2"></span>
                Connected
              </Badge>
            ) : (
              <Badge variant="outline" className="border-red-500/50 text-red-400 bg-red-500/10">
                <span className="w-2 h-2 bg-red-400 rounded-full mr-2"></span>
                Offline
              </Badge>
            )}
            <Badge variant="outline" className="border-accent text-accent">
              Beta
            </Badge>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Sidebar - Query Panel */}
          <aside className="lg:col-span-1">
            <div className="sticky top-24">
              {/* Query Form */}
              <Card className="p-6 bg-card border-border">
                <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                  <Zap className="w-5 h-5 text-accent" />
                  New Query
                </h2>

                <form onSubmit={handleSubmitQuery} className="space-y-4">
                  <div>
                    <label className="text-sm font-medium text-foreground mb-2 block">
                      Security Question
                    </label>
                    <Textarea
                      placeholder="Ask about vulnerabilities, Web3 security, audit findings..."
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      className="min-h-24 bg-input border-border text-foreground placeholder:text-muted-foreground focus:border-accent focus:ring-accent"
                      disabled={loading || !apiConnected}
                    />
                  </div>

                  <Button
                    type="submit"
                    disabled={loading || !query.trim() || !apiConnected}
                    className="w-full bg-primary hover:bg-primary/90 text-primary-foreground"
                  >
                    {loading ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Analyzing...
                      </>
                    ) : !apiConnected ? (
                      <>
                        <Shield className="w-4 h-4 mr-2" />
                        API Offline
                      </>
                    ) : (
                      <>
                        <Send className="w-4 h-4 mr-2" />
                        Submit Query
                      </>
                    )}
                  </Button>

                  {!apiConnected && (
                    <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-xs text-red-400">
                      Backend API is not available. Make sure the server is running.
                    </div>
                  )}
                </form>

                {/* Quick Tips */}
                <div className="mt-6 pt-6 border-t border-border">
                  <h3 className="text-sm font-semibold mb-3 text-foreground">Quick Tips</h3>
                  <ul className="space-y-2 text-xs text-muted-foreground">
                    <li className="flex gap-2">
                      <span className="text-accent">•</span>
                      <span>Ask about specific vulnerabilities</span>
                    </li>
                    <li className="flex gap-2">
                      <span className="text-accent">•</span>
                      <span>Request remediation guidance</span>
                    </li>
                    <li className="flex gap-2">
                      <span className="text-accent">•</span>
                      <span>Inquire about Web3 security patterns</span>
                    </li>
                  </ul>
                </div>
              </Card>
            </div>
          </aside>

          {/* Right Content - Results */}
          <div className="lg:col-span-2">
            {results.length === 0 ? (
              <div className="text-center py-16">
                <div className="inline-block p-4 bg-primary/10 rounded-lg mb-4">
                  <Shield className="w-12 h-12 text-primary" />
                </div>
                <h2 className="text-2xl font-bold mb-2">Welcome to Security LLM</h2>
                <p className="text-muted-foreground max-w-md mx-auto">
                  Ask questions about vulnerability assessment, Web3 auditing, and security best practices. Our AI assistant is trained on thousands of HackerOne, Immunefi, and HackenProof reports.
                </p>
              </div>
            ) : (
              <div className="space-y-6">
                {results.map((result) => (
                  <Card key={result.id} className="p-6 bg-card border-border">
                    {/* Query Header */}
                    <div className="mb-4 pb-4 border-b border-border">
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1">
                          <p className="text-sm text-muted-foreground mb-1">Your Query</p>
                          <p className="text-foreground font-medium">{result.query}</p>
                        </div>
                        {result.loading && (
                          <Badge variant="secondary" className="bg-accent/20 text-accent">
                            <Loader2 className="w-3 h-3 mr-1 animate-spin" />
                            Analyzing
                          </Badge>
                        )}
                        {result.error && (
                          <Badge variant="secondary" className="bg-red-500/20 text-red-400">
                            Error
                          </Badge>
                        )}
                      </div>
                    </div>

                    {/* Answer */}
                    {result.loading ? (
                      <div className="space-y-3">
                        <div className="h-4 bg-muted rounded w-3/4"></div>
                        <div className="h-4 bg-muted rounded w-full"></div>
                        <div className="h-4 bg-muted rounded w-5/6"></div>
                      </div>
                    ) : (
                      <>
                        <div className="mb-6">
                          <p className="text-sm text-muted-foreground mb-2">Assistant Response</p>
                          <p className="text-foreground leading-relaxed">{result.answer}</p>
                        </div>

                        {/* Sources */}
                        {result.sources && result.sources.length > 0 && (
                          <div className="pt-4 border-t border-border">
                            <p className="text-sm font-semibold text-foreground mb-3">Sources</p>
                            <div className="space-y-2">
                              {result.sources.map((source, idx) => (
                                <div
                                  key={idx}
                                  className="flex items-start gap-3 p-3 bg-secondary/30 rounded-lg border border-border"
                                >
                                  <CheckCircle className="w-4 h-4 text-accent flex-shrink-0 mt-0.5" />
                                  <div className="flex-1 min-w-0">
                                    <p className="text-sm font-medium text-foreground">{source.title}</p>
                                    <p className="text-xs text-muted-foreground">{source.source}</p>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </>
                    )}
                  </Card>
                ))}
                <div ref={resultsEndRef} />
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
