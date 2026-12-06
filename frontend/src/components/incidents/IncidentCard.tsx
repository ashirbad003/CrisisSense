"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle, Edit3, XCircle, MapPin, Users, Activity, ShieldAlert } from "lucide-react";
import { Incident } from "@/types";

interface IncidentCardProps {
  incident: Incident;
  onConfirm: (id: string) => void;
  onReject: (id: string, reason: string) => void;
  onEdit: (id: string, payload: Record<string, unknown>) => void;
  t: Record<string, string>;
}

const PRIORITY_STYLES: Record<string, string> = {
  critical: "border-red-500/60 bg-red-950/20 text-red-400",
  high: "border-orange-500/60 bg-orange-950/20 text-orange-400",
  medium: "border-yellow-500/60 bg-yellow-950/20 text-yellow-400",
  low: "border-emerald-500/60 bg-emerald-950/20 text-emerald-400",
  unknown: "border-slate-500/60 bg-slate-900/40 text-slate-300",
};

export function IncidentCard({ incident, onConfirm, onReject, onEdit, t }: IncidentCardProps) {
  const [editing, setEditing] = useState(false);
  const [locInput, setLocInput] = useState(incident.location_normalized || incident.location_raw || "");
  const [peopleInput, setPeopleInput] = useState(incident.people_count?.toString() || "");
  const [rejecting, setRejecting] = useState(false);
  const [rejectReason, setRejectReason] = useState("");

  const badgeStyle = PRIORITY_STYLES[incident.priority] || PRIORITY_STYLES.unknown;

  return (
    <article
      className="rounded-xl border border-slate-700/80 bg-[#161f33] p-4 shadow-md transition-colors hover:border-slate-600"
      aria-label={`Incident ${incident.id}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2">
          <span className="font-mono text-xs text-slate-400">{incident.id}</span>
          <span className={`rounded-md border px-2 py-0.5 text-xs font-bold uppercase ${badgeStyle}`}>
            {incident.priority}
          </span>
          <span className="rounded-md bg-slate-800 px-2 py-0.5 text-xs text-slate-300 capitalize">
            {incident.category.replace("_", " ")}
          </span>
          <span className="rounded-md bg-slate-800 px-2 py-0.5 text-xs text-cyan-300">
            {incident.language || "unknown"}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {incident.verification_required && (
            <span className="flex items-center gap-1 rounded-md bg-amber-500/20 border border-amber-500/50 px-2 py-0.5 text-xs font-semibold text-amber-300">
              <ShieldAlert className="h-3.5 w-3.5" />
              {t.needsVerification}
            </span>
          )}
          <span className="text-xs text-slate-400">
            {new Date(incident.created_at).toLocaleString()}
          </span>
        </div>
      </div>

      <p className="mb-3 rounded-lg bg-slate-900/70 p-3 text-sm text-slate-100 border border-slate-800">
        {incident.masked_message || incident.original_message || "No message content"}
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs text-slate-300 mb-3">
        <div className="flex items-center gap-1.5">
          <MapPin className="h-3.5 w-3.5 text-slate-400 shrink-0" />
          <span>
            Location:{" "}
            <strong className="text-slate-100">
              {incident.location_normalized || incident.location_raw || "Unknown"}
            </strong>
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <Users className="h-3.5 w-3.5 text-slate-400 shrink-0" />
          <span>
            People:{" "}
            <strong className="text-slate-100">
              {incident.people_count !== null ? incident.people_count : "Unknown"}
            </strong>
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          <Activity className="h-3.5 w-3.5 text-slate-400 shrink-0" />
          <span>
            Injuries:{" "}
            <strong className="text-slate-100">
              {incident.injuries_reported === true
                ? `Yes (${incident.injuries_count ?? "unspecified"})`
                : incident.injuries_reported === false
                ? "None reported"
                : "Unknown"}
            </strong>
          </span>
        </div>
      </div>

      <div className="mb-3 text-xs text-slate-300">
        <span className="text-slate-400">Explanation: </span>
        {incident.reason}
        <span className="ml-2 text-slate-400">
          (Confidence: {Math.round(incident.confidence * 100)}%)
        </span>
      </div>

      {incident.resources_needed && incident.resources_needed.length > 0 && (
        <div className="mb-3 flex flex-wrap gap-1.5">
          {incident.resources_needed.map((res, idx) => (
            <span
              key={idx}
              className="rounded-full bg-indigo-950/70 border border-indigo-700/50 px-2.5 py-0.5 text-xs text-indigo-200"
            >
              {res}
            </span>
          ))}
        </div>
      )}

      {editing && (
        <div className="mb-3 rounded-lg border border-slate-700 bg-slate-900/80 p-3 space-y-2">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <input
              type="text"
              value={locInput}
              onChange={(e) => setLocInput(e.target.value)}
              placeholder="Verified Location"
              className="rounded bg-slate-800 border border-slate-700 px-2.5 py-1.5 text-xs text-white"
            />
            <input
              type="number"
              value={peopleInput}
              onChange={(e) => setPeopleInput(e.target.value)}
              placeholder="People Count"
              className="rounded bg-slate-800 border border-slate-700 px-2.5 py-1.5 text-xs text-white"
            />
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => {
                onEdit(incident.id, {
                  location_normalized: locInput || null,
                  people_count: peopleInput ? parseInt(peopleInput, 10) : null,
                });
                setEditing(false);
              }}
              className="rounded bg-blue-600 px-3 py-1 text-xs font-medium text-white hover:bg-blue-500"
            >
              Save Changes
            </button>
            <button
              onClick={() => setEditing(false)}
              className="rounded bg-slate-700 px-3 py-1 text-xs text-slate-200 hover:bg-slate-600"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {rejecting && (
        <div className="mb-3 rounded-lg border border-red-800/60 bg-red-950/30 p-3 space-y-2">
          <input
            type="text"
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
            placeholder="Required: Reason for rejection"
            className="w-full rounded bg-slate-900 border border-slate-700 px-2.5 py-1.5 text-xs text-white"
          />
          <div className="flex gap-2">
            <button
              onClick={() => {
                if (rejectReason.trim().length >= 3) {
                  onReject(incident.id, rejectReason.trim());
                  setRejecting(false);
                }
              }}
              className="rounded bg-red-600 px-3 py-1 text-xs font-medium text-white hover:bg-red-500"
            >
              Submit Rejection
            </button>
            <button
              onClick={() => setRejecting(false)}
              className="rounded bg-slate-700 px-3 py-1 text-xs text-slate-200 hover:bg-slate-600"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-800">
        <span className="text-xs text-slate-400">
          Status: <strong className="text-slate-200 uppercase">{incident.status.replace("_", " ")}</strong>
        </span>
        <div className="flex items-center gap-2">
          <button
            onClick={() => onConfirm(incident.id)}
            className="flex items-center gap-1 rounded-md bg-emerald-600/20 border border-emerald-500/40 px-2.5 py-1 text-xs font-semibold text-emerald-300 hover:bg-emerald-600/30"
          >
            <CheckCircle className="h-3.5 w-3.5" />
            {t.confirm}
          </button>
          <button
            onClick={() => setEditing(!editing)}
            className="flex items-center gap-1 rounded-md bg-blue-600/20 border border-blue-500/40 px-2.5 py-1 text-xs font-semibold text-blue-300 hover:bg-blue-600/30"
          >
            <Edit3 className="h-3.5 w-3.5" />
            {t.edit}
          </button>
          <button
            onClick={() => setRejecting(!rejecting)}
            className="flex items-center gap-1 rounded-md bg-red-600/20 border border-red-500/40 px-2.5 py-1 text-xs font-semibold text-red-300 hover:bg-red-600/30"
          >
            <XCircle className="h-3.5 w-3.5" />
            {t.reject}
          </button>
        </div>
      </div>
    </article>
  );
}
