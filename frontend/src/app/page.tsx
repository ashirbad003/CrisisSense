"use client";

import React, { useEffect, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  AlertOctagon,
  BarChart3,
  CheckSquare,
  Globe,
  Layers,
  LayoutDashboard,
  Map as MapIcon,
  Mic,
  Play,
  Pause,
  RotateCcw,
  Send,
  Settings,
  ShieldCheck,
  Siren,
  Truck,
  LogOut,
  Search,
} from "lucide-react";
import { api, setToken, clearToken } from "@/services/api";
import { Incident, AnalyticsOverview, ResourceSuggestion, TrustMetrics } from "@/types";
import { TRANSLATIONS, InterfaceLang } from "@/lib/i18n";
import { IncidentCard } from "@/components/incidents/IncidentCard";
import { LiveMap } from "@/components/maps/LiveMap";
import { AnalyticsCharts } from "@/components/analytics/AnalyticsCharts";

type NavTab =
  | "overview"
  | "live"
  | "queue"
  | "verification"
  | "resources"
  | "map"
  | "analytics"
  | "trust"
  | "simulate"
  | "settings";

const SAMPLE_SIM_MESSAGES = [
  "🚨 5 people trapped on roof in Sundarbans, water rising fast, need boat immediately!",
  "Paani bhar raha hai ghar mein, 3 log phanse hain, madad bhejo!",
  "Bonna hoyeche, amar bari te jol dhukche, sahajyo chai",
  "Cyclone damaged power lines in Puri, elderly need drinking water",
  "2 people injured in building collapse near Howrah Station, need ambulance!",
];

export default function CrisisSenseDashboard() {
  const router = useRouter();
  const [lang, setLang] = useState<InterfaceLang>("en");
  const t = TRANSLATIONS[lang];

  const [activeTab, setActiveTab] = useState<NavTab>("overview");
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [username, setUsername] = useState("operator");
  const [password, setPassword] = useState("Operator!2026");
  const [authError, setAuthError] = useState("");

  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [queue, setQueue] = useState<Record<string, Incident[]>>({});
  const [resources, setResources] = useState<ResourceSuggestion[]>([]);
  const [resourceDisclaimer, setResourceDisclaimer] = useState("");
  const [trust, setTrust] = useState<TrustMetrics | null>(null);

  const [newMessage, setNewMessage] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const [simRunning, setSimRunning] = useState(false);
  const [simIndex, setSimIndex] = useState(0);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const loadData = useCallback(async () => {
    try {
      const [ov, incRes, qRes, resData, trustData] = await Promise.all([
        api.getOverview(),
        api.getIncidents(
          `?${priorityFilter ? `priority=${priorityFilter}&` : ""}${
            searchQuery ? `search=${encodeURIComponent(searchQuery)}` : ""
          }`
        ),
        api.getQueue(),
        api.getResourceSuggestions(),
        api.getTrustMetrics(),
      ]);
      setOverview(ov);
      setIncidents(incRes.items);
      setQueue(qRes);
      setResources(resData.items);
      setResourceDisclaimer(resData.disclaimer);
      setTrust(trustData);
      setIsAuthenticated(true);
    } catch {
      clearToken();
      setIsAuthenticated(false);
      router.replace("/login");
    }
  }, [priorityFilter, searchQuery, router]);

  useEffect(() => {
    const hasToken =
      typeof window !== "undefined" &&
      (localStorage.getItem("crisissense_token") || sessionStorage.getItem("crisissense_token"));
    if (!hasToken) {
      router.replace("/login");
      return;
    }
    loadData();
  }, [loadData, router]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError("");
    try {
      const res = await api.login(username, password);
      setToken(res.access_token);
      setIsAuthenticated(true);
      await loadData();
      showToast(`Signed in as ${res.username} (${res.role})`);
    } catch (err: unknown) {
      setAuthError(err instanceof Error ? err.message : "Login failed");
    }
  };

  const handleLogout = () => {
    clearToken();
    if (typeof window !== "undefined") {
      sessionStorage.removeItem("crisissense_token");
      sessionStorage.removeItem("crisissense_user");
      localStorage.removeItem("crisissense_user");
    }
    setIsAuthenticated(false);
    router.replace("/login");
  };

  const handleProcessMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newMessage.trim()) return;
    setLoading(true);
    try {
      await api.processReport(newMessage.trim(), "web");
      setNewMessage("");
      await loadData();
      showToast("Emergency message processed through 5-agent pipeline.");
    } catch (err: unknown) {
      showToast(err instanceof Error ? err.message : "Failed to process message");
    } finally {
      setLoading(false);
    }
  };

  const handleVoiceInput = () => {
    if (typeof window === "undefined") return;
    const SpeechRecognition =
      (window as unknown as { SpeechRecognition?: new () => unknown; webkitSpeechRecognition?: new () => unknown })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => unknown }).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      showToast("Speech recognition not supported in this browser. Please type manually.");
      return;
    }
    const recognition = new SpeechRecognition() as {
      lang: string;
      onresult: (e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
      onerror: () => void;
      start: () => void;
    };
    recognition.lang = lang === "hi" ? "hi-IN" : lang === "bn" ? "bn-IN" : "en-IN";
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      setNewMessage((prev) => (prev ? `${prev} ${transcript}` : transcript));
    };
    recognition.onerror = () => showToast("Voice capture failed. Please type manually.");
    recognition.start();
  };

  const handleConfirm = async (id: string) => {
    await api.confirmIncident(id, "Confirmed via Command Center");
    await loadData();
    showToast(`Incident ${id} confirmed.`);
  };

  const handleReject = async (id: string, reason: string) => {
    await api.rejectIncident(id, reason);
    await loadData();
    showToast(`Incident ${id} rejected.`);
  };

  const handleEdit = async (id: string, payload: Record<string, unknown>) => {
    await api.editIncident(id, payload);
    await loadData();
    showToast(`Incident ${id} updated with audit trail.`);
  };

  useEffect(() => {
    if (!simRunning) return;
    if (simIndex >= SAMPLE_SIM_MESSAGES.length) {
      setSimRunning(false);
      showToast("Simulation Night replay completed.");
      return;
    }
    const timer = setTimeout(async () => {
      try {
        await api.processReport(SAMPLE_SIM_MESSAGES[simIndex], "simulation");
        setSimIndex((i) => i + 1);
        await loadData();
      } catch {
        setSimRunning(false);
      }
    }, 1800);
    return () => clearTimeout(timer);
  }, [simRunning, simIndex, loadData]);

  if (!isAuthenticated) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center p-4 bg-[#0a0f1c]">
        <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-[#161f33] p-6 shadow-2xl">
          <div className="flex items-center gap-3 mb-4">
            <Siren className="h-8 w-8 text-red-500" />
            <div>
              <h1 className="text-xl font-bold text-white">{t.appTitle}</h1>
              <p className="text-xs text-slate-400">{t.tagline}</p>
            </div>
          </div>
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Username</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            {authError && <p className="text-xs text-red-400">{authError}</p>}
            <button
              type="submit"
              className="w-full rounded-lg bg-red-600 py-2.5 text-sm font-semibold text-white hover:bg-red-500"
            >
              Sign In to Command Center
            </button>
          </form>
          <p className="mt-4 text-[11px] text-amber-300/90 border-t border-slate-800 pt-3">
            {t.disclaimer}
          </p>
        </div>
      </main>
    );
  }

  const navItems: { id: NavTab; label: string; icon: React.ReactNode }[] = [
    { id: "overview", label: t.navOverview, icon: <LayoutDashboard className="h-4 w-4" /> },
    { id: "live", label: t.navLiveIncidents, icon: <AlertOctagon className="h-4 w-4" /> },
    { id: "queue", label: t.navQueue, icon: <Layers className="h-4 w-4" /> },
    { id: "verification", label: t.navVerification, icon: <CheckSquare className="h-4 w-4" /> },
    { id: "resources", label: t.navResources, icon: <Truck className="h-4 w-4" /> },
    { id: "map", label: t.navMap, icon: <MapIcon className="h-4 w-4" /> },
    { id: "analytics", label: t.navAnalytics, icon: <BarChart3 className="h-4 w-4" /> },
    { id: "trust", label: t.navTrust, icon: <ShieldCheck className="h-4 w-4" /> },
    { id: "simulate", label: t.navSimulate, icon: <Play className="h-4 w-4" /> },
    { id: "settings", label: t.navSettings, icon: <Settings className="h-4 w-4" /> },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#0a0f1c]">
      {/* Persistent Safety Disclaimer */}
      <div className="bg-amber-950/90 border-b border-amber-700/60 px-4 py-1.5 text-center text-[11px] font-semibold text-amber-200">
        {t.disclaimer}
      </div>

      {/* Top Header */}
      <header className="border-b border-slate-800 bg-[#111827] px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Siren className="h-6 w-6 text-red-500" />
          <div>
            <h1 className="text-lg font-bold text-white leading-tight">{t.appTitle}</h1>
            <p className="text-xs text-slate-400">{t.tagline}</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1">
            <Globe className="h-3.5 w-3.5 text-slate-400" />
            <select
              aria-label="Interface Language"
              value={lang}
              onChange={(e) => setLang(e.target.value as InterfaceLang)}
              className="bg-transparent text-xs text-slate-200 focus:outline-none"
            >
              <option value="en" className="bg-slate-900">English</option>
              <option value="hi" className="bg-slate-900">हिन्दी (Hindi)</option>
              <option value="bn" className="bg-slate-900">বাংলা (Bengali)</option>
            </select>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-slate-800"
          >
            <LogOut className="h-3.5 w-3.5" />
            Logout
          </button>
        </div>
      </header>

      <div className="flex flex-1 flex-col md:flex-row">
        {/* Sidebar Navigation */}
        <nav className="w-full md:w-56 border-b md:border-b-0 md:border-r border-slate-800 bg-[#111827] p-3 flex md:flex-col gap-1 overflow-x-auto">
          {navItems.map((item) => (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium whitespace-nowrap transition-colors ${
                activeTab === item.id
                  ? "bg-red-600/20 text-red-400 border border-red-500/40"
                  : "text-slate-300 hover:bg-slate-800/70"
              }`}
            >
              {item.icon}
              {item.label}
            </button>
          ))}
        </nav>

        {/* Main Content */}
        <main className="flex-1 p-4 md:p-6 space-y-6 overflow-y-auto">
          {toast && (
            <div className="fixed bottom-4 right-4 z-50 rounded-lg border border-cyan-500/50 bg-slate-900 px-4 py-2.5 text-xs font-medium text-cyan-200 shadow-lg">
              {toast}
            </div>
          )}

          {/* Message Intake Bar */}
          <form onSubmit={handleProcessMessage} className="rounded-xl border border-slate-700/80 bg-[#161f33] p-4">
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={newMessage}
                onChange={(e) => setNewMessage(e.target.value)}
                placeholder="Enter citizen emergency message (English, Hindi, Bengali, Romanized)..."
                className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white placeholder-slate-500"
              />
              <button
                type="button"
                onClick={handleVoiceInput}
                className="flex items-center justify-center gap-1.5 rounded-lg border border-slate-600 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
              >
                <Mic className="h-4 w-4" />
                {t.voiceInput}
              </button>
              <button
                type="submit"
                disabled={loading}
                className="flex items-center justify-center gap-1.5 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-500 disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                {loading ? "Processing..." : t.submitReport}
              </button>
            </div>
          </form>

          {/* OVERVIEW TAB */}
          {activeTab === "overview" && overview && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
                {[
                  { label: t.totalReports, val: overview.total_reports, color: "text-white" },
                  { label: t.criticalIncidents, val: overview.critical_incidents, color: "text-red-400" },
                  { label: t.highPriority, val: overview.high_priority, color: "text-orange-400" },
                  { label: t.pendingVerification, val: overview.pending_verification, color: "text-amber-400" },
                  { label: t.confirmedIncidents, val: overview.confirmed_incidents, color: "text-emerald-400" },
                  { label: t.rejectedReports, val: overview.rejected_reports, color: "text-slate-400" },
                  { label: t.activeSuggestions, val: overview.active_resource_suggestions, color: "text-cyan-400" },
                ].map((stat, i) => (
                  <div key={i} className="rounded-xl border border-slate-800 bg-[#161f33] p-3">
                    <p className="text-[11px] text-slate-400">{stat.label}</p>
                    <p className={`text-2xl font-bold mt-1 ${stat.color}`}>{stat.val}</p>
                  </div>
                ))}
              </div>
              <AnalyticsCharts overview={overview} />
            </div>
          )}

          {/* LIVE INCIDENTS TAB */}
          {activeTab === "live" && (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-2">
                <div className="relative flex-1 min-w-[200px]">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Search incidents by ID, location, reason..."
                    className="w-full rounded-lg border border-slate-700 bg-slate-900 pl-9 pr-3 py-2 text-xs text-white"
                  />
                </div>
                <select
                  value={priorityFilter}
                  onChange={(e) => setPriorityFilter(e.target.value)}
                  className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
                >
                  <option value="">All Priorities</option>
                  <option value="critical">CRITICAL</option>
                  <option value="high">HIGH</option>
                  <option value="medium">MEDIUM</option>
                  <option value="low">LOW</option>
                  <option value="unknown">UNKNOWN</option>
                </select>
              </div>
              <div className="grid grid-cols-1 gap-4">
                {incidents.length === 0 ? (
                  <p className="text-sm text-slate-400">No incidents found.</p>
                ) : (
                  incidents.map((inc) => (
                    <IncidentCard
                      key={inc.id}
                      incident={inc}
                      onConfirm={handleConfirm}
                      onReject={handleReject}
                      onEdit={handleEdit}
                      t={t}
                    />
                  ))
                )}
              </div>
            </div>
          )}

          {/* EMERGENCY QUEUE TAB */}
          {activeTab === "queue" && (
            <div className="space-y-6">
              {(["critical", "high", "medium", "low"] as const).map((prio) => (
                <section key={prio} className="space-y-3">
                  <h2 className="text-sm font-bold uppercase tracking-wider text-slate-300 border-b border-slate-800 pb-1">
                    {prio} ({(queue[prio] || []).length})
                  </h2>
                  <div className="grid grid-cols-1 gap-3">
                    {(queue[prio] || []).map((inc) => (
                      <IncidentCard
                        key={inc.id}
                        incident={inc}
                        onConfirm={handleConfirm}
                        onReject={handleReject}
                        onEdit={handleEdit}
                        t={t}
                      />
                    ))}
                  </div>
                </section>
              ))}
            </div>
          )}

          {/* VERIFICATION CENTER TAB */}
          {activeTab === "verification" && (
            <div className="space-y-4">
              <h2 className="text-base font-semibold text-white">Human Verification Center</h2>
              <div className="grid grid-cols-1 gap-4">
                {incidents
                  .filter((i) => i.verification_required || i.status === "pending_verification")
                  .map((inc) => (
                    <IncidentCard
                      key={inc.id}
                      incident={inc}
                      onConfirm={handleConfirm}
                      onReject={handleReject}
                      onEdit={handleEdit}
                      t={t}
                    />
                  ))}
              </div>
            </div>
          )}

          {/* RESOURCE PLANNER TAB */}
          {activeTab === "resources" && (
            <div className="space-y-4">
              <div className="rounded-lg border border-amber-500/40 bg-amber-950/20 p-3 text-xs text-amber-200">
                {resourceDisclaimer || t.resourceDisclaimer}
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {resources.map((r) => (
                  <div key={r.id} className="rounded-xl border border-slate-700/80 bg-[#161f33] p-4">
                    <div className="flex justify-between items-center mb-1">
                      <span className="font-semibold text-sm text-white">{r.resource_type}</span>
                      <span className="text-xs uppercase font-bold text-orange-400">{r.priority}</span>
                    </div>
                    <p className="text-xs text-slate-300 mb-2">{r.reason}</p>
                    <div className="flex justify-between text-[11px] text-slate-400">
                      <span>Incident: {r.incident_id}</span>
                      <span>Confidence: {Math.round(r.confidence * 100)}%</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* LIVE MAP TAB */}
          {activeTab === "map" && <LiveMap incidents={incidents} />}

          {/* ANALYTICS TAB */}
          {activeTab === "analytics" && <AnalyticsCharts overview={overview} />}

          {/* TRUST & ACCURACY TAB */}
          {activeTab === "trust" && trust && (
            <div className="space-y-4">
              <h2 className="text-base font-semibold text-white">Trust & Accuracy (Ground-Truth Evaluation)</h2>
              {trust.metrics ? (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="rounded-xl border border-slate-700 bg-[#161f33] p-4">
                    <p className="text-xs text-slate-400">Language Detection Accuracy</p>
                    <p className="text-2xl font-bold text-emerald-400">
                      {Math.round(trust.metrics.language_detection_accuracy * 100)}%
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-700 bg-[#161f33] p-4">
                    <p className="text-xs text-slate-400">Urgency Classification Accuracy</p>
                    <p className="text-2xl font-bold text-cyan-400">
                      {Math.round(trust.metrics.urgency_classification_accuracy * 100)}%
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-700 bg-[#161f33] p-4">
                    <p className="text-xs text-slate-400">Verification Flag Accuracy</p>
                    <p className="text-2xl font-bold text-amber-400">
                      {Math.round(trust.metrics.verification_flag_accuracy * 100)}%
                    </p>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-slate-400">{trust.note}</p>
              )}
              {trust.operational_breakdown && (
                <div className="rounded-xl border border-slate-800 bg-[#161f33] p-4 text-xs text-slate-300">
                  Evaluated Labelled Cases: <strong>{trust.evaluated_cases}</strong> | Human-Reviewed Reports:{" "}
                  <strong>{trust.operational_breakdown.human_reviewed_reports}</strong> | Unreviewed Predictions:{" "}
                  <strong>{trust.operational_breakdown.unreviewed_predictions}</strong>
                </div>
              )}
            </div>
          )}

          {/* SIMULATE NIGHT TAB */}
          {activeTab === "simulate" && (
            <div className="rounded-xl border border-slate-700 bg-[#161f33] p-5 space-y-4">
              <h2 className="text-base font-semibold text-white">Simulate Night: Disaster Replay</h2>
              <p className="text-xs text-slate-300">
                Replay deterministic multilingual emergency messages into the live triage pipeline.
                Progress: {simIndex} / {SAMPLE_SIM_MESSAGES.length}
              </p>
              <div className="flex gap-2">
                <button
                  onClick={() => setSimRunning(true)}
                  disabled={simRunning}
                  className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5" /> Start / Resume
                </button>
                <button
                  onClick={() => setSimRunning(false)}
                  className="flex items-center gap-1.5 rounded-lg bg-amber-600 px-3 py-2 text-xs font-semibold text-white hover:bg-amber-500"
                >
                  <Pause className="h-3.5 w-3.5" /> Pause
                </button>
                <button
                  onClick={() => {
                    setSimRunning(false);
                    setSimIndex(0);
                  }}
                  className="flex items-center gap-1.5 rounded-lg bg-slate-700 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-600"
                >
                  <RotateCcw className="h-3.5 w-3.5" /> Reset
                </button>
              </div>
            </div>
          )}

          {/* SETTINGS TAB */}
          {activeTab === "settings" && (
            <div className="rounded-xl border border-slate-700 bg-[#161f33] p-5 space-y-2 text-xs text-slate-300">
              <h2 className="text-base font-semibold text-white mb-2">Command Center Settings</h2>
              <p>Active Interface Language: <strong>{lang.toUpperCase()}</strong></p>
              <p>Backend API: <strong>{process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"}</strong></p>
              <p>Prompt Registry Version: <strong>v1</strong></p>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
