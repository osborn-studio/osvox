import { useEffect, useState } from "react";
import type { AuditEvent, ModelPolicy, RetentionPolicy, TokenBalance, TokenLedgerEntry } from "@voxlog/contracts";
import { client } from "../api";

interface PlaceholderCard {
  title: string;
  note: string;
}

const PLACEHOLDER_CARDS: PlaceholderCard[] = [
  { title: "Users & Roles", note: "Not available in this build." }
];

export function AdminView() {
  const [balance, setBalance] = useState<TokenBalance | null>(null);
  const [balanceLoading, setBalanceLoading] = useState(true);

  const [ledger, setLedger] = useState<TokenLedgerEntry[]>([]);
  const [ledgerLoading, setLedgerLoading] = useState(true);

  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [auditLoading, setAuditLoading] = useState(true);

  const [policy, setPolicy] = useState<ModelPolicy | null>(null);
  const [policyLoading, setPolicyLoading] = useState(true);

  const [retention, setRetention] = useState<RetentionPolicy | null>(null);
  const [retentionLoading, setRetentionLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    setPolicyLoading(true);
    client.getModelPolicy().then((result) => {
      if (!mounted) return;
      setPolicy(result);
      setPolicyLoading(false);
    });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    setRetentionLoading(true);
    client.getRetentionPolicy().then((result) => {
      if (!mounted) return;
      setRetention(result);
      setRetentionLoading(false);
    });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    setAuditLoading(true);
    client.getAuditEvents().then((result) => {
      if (!mounted) return;
      setAudit(result);
      setAuditLoading(false);
    });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    setBalanceLoading(true);
    client.getTokenBalance().then((result) => {
      if (!mounted) return;
      setBalance(result);
      setBalanceLoading(false);
    });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    setLedgerLoading(true);
    client.getTokenLedger().then((result) => {
      if (!mounted) return;
      setLedger(result);
      setLedgerLoading(false);
    });
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <section>
      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <p className="section-title">Token usage</p>
        {balanceLoading ? (
          <div className="empty-state">Loading balance…</div>
        ) : !balance ? (
          <div className="empty-state">No balance available.</div>
        ) : (
          <p className="list-item-title" style={{ marginTop: 0 }}>
            {balance.balance.toLocaleString()} {balance.currency}
            <span className="list-item-meta" style={{ display: "inline-flex", marginLeft: "0.75rem" }}>
              <span className="badge badge--muted">{balance.scopeType}</span>
              <span>Updated: {balance.updatedAt || "unknown"}</span>
            </span>
          </p>
        )}

        <p className="section-title" style={{ marginTop: "1.25rem" }}>
          Recent ledger entries
        </p>
        {ledgerLoading ? (
          <div className="empty-state">Loading ledger…</div>
        ) : ledger.length === 0 ? (
          <div className="empty-state">No ledger entries yet.</div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className="table">
              <thead>
                <tr>
                  <th>Spend type</th>
                  <th>Delta</th>
                  <th>Balance after</th>
                  <th>Description</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {ledger.map((entry) => (
                  <tr key={entry.id}>
                    <td>
                      <span className="badge badge--muted">{entry.spendType}</span>
                    </td>
                    <td>{entry.delta}</td>
                    <td>{entry.balanceAfter}</td>
                    <td>{entry.description}</td>
                    <td>{entry.createdAt}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <p className="section-title" style={{ marginTop: 0 }}>Audit log</p>
        {auditLoading ? (
          <div className="empty-state">Loading audit events…</div>
        ) : audit.length === 0 ? (
          <div className="empty-state">No audit events yet.</div>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table className="table">
              <thead>
                <tr>
                  <th>Action</th>
                  <th>Target</th>
                  <th>Workspace</th>
                  <th>Details</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {audit.map((event) => (
                  <tr key={event.id}>
                    <td>
                      <span className="badge badge--muted">{event.action}</span>
                    </td>
                    <td>{event.targetId ?? "—"}</td>
                    <td>{event.workspaceId ?? "—"}</td>
                    <td>{Object.keys(event.metadata).length ? JSON.stringify(event.metadata) : "—"}</td>
                    <td>{event.createdAt}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <p className="section-title" style={{ marginTop: 0 }}>Model routing</p>
        {policyLoading ? (
          <div className="empty-state">Loading policy…</div>
        ) : !policy ? (
          <div className="empty-state">No policy available.</div>
        ) : (
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
            <span className="badge badge--muted">
              Answerer: {policy.answerer}
              {policy.answererOverride ? " (override)" : " (default)"}
            </span>
            <span className="badge badge--muted">
              ASR: {policy.asrAdapter}
              {policy.asrAdapterOverride ? " (override)" : " (default)"}
            </span>
            <span className="badge badge--muted">
              LLM: {policy.llmConfigured ? `configured (${policy.llmModel ?? "?"})` : "not configured"}
            </span>
            <span className="list-item-meta">
              Available answerers: {policy.availableAnswerers.join(", ") || "—"} · ASR: {policy.availableAsrAdapters.join(", ") || "—"}
            </span>
          </div>
        )}
      </div>

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <p className="section-title" style={{ marginTop: 0 }}>Retention policy</p>
        {retentionLoading ? (
          <div className="empty-state">Loading retention policy…</div>
        ) : !retention ? (
          <div className="empty-state">No retention policy available.</div>
        ) : (
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", alignItems: "center" }}>
            <span className="badge badge--muted">
              Audio: {retention.audioRetentionDays}d
              {retention.audioRetentionDaysOverride !== null ? " (override)" : " (default)"}
            </span>
            <span className="badge badge--muted">
              Transcripts: {retention.transcriptRetentionDays}d
              {retention.transcriptRetentionDaysOverride !== null ? " (override)" : " (default)"}
            </span>
            <span className="badge badge--muted">
              Memory: {retention.memoryRetentionDays}d
              {retention.memoryRetentionDaysOverride !== null ? " (override)" : " (default)"}
            </span>
            <span className="badge badge--muted">
              Auto-delete: {retention.autoDeleteEnabled ? "on" : "off"}
              {retention.autoDeleteOverride !== null ? " (override)" : " (default)"}
            </span>
          </div>
        )}
      </div>

      <p className="section-title">Enterprise admin</p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "1rem" }}>
        {PLACEHOLDER_CARDS.map((c) => (
          <div key={c.title} className="card">
            <p className="list-item-title" style={{ marginTop: 0 }}>
              {c.title}
            </p>
            <div className="empty-state" style={{ padding: "0.5rem 0", textAlign: "left" }}>
              {c.note}
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
