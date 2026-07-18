import { FormEvent, useCallback, useEffect, useState } from "react";
import type {
  AdminRole,
  AdminUser,
  AuditEvent,
  IssuedCredential,
  ModelPolicy,
  RetentionPolicy,
  TokenBalance,
  TokenLedgerEntry
} from "@voxlog/contracts";
import { client } from "../api";
import { ApiError } from "../api/client";

const ROLE_OPTIONS: Array<{ value: AdminRole; label: string }> = [
  { value: "member", label: "Member" },
  { value: "product_manager", label: "Product manager" },
  { value: "tech_lead", label: "Tech lead" },
  { value: "engineering_manager", label: "Engineering manager" },
  { value: "admin", label: "Administrator" }
];

export function AdminView() {
  const [balance, setBalance] = useState<TokenBalance | null>(null);
  const [ledger, setLedger] = useState<TokenLedgerEntry[]>([]);
  const [usageLoading, setUsageLoading] = useState(true);

  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [policy, setPolicy] = useState<ModelPolicy | null>(null);
  const [retention, setRetention] = useState<RetentionPolicy | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [adminLoading, setAdminLoading] = useState(true);
  const [adminError, setAdminError] = useState<ApiError | null>(null);

  const [tokenInput, setTokenInput] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newDisplayName, setNewDisplayName] = useState("");
  const [newRole, setNewRole] = useState<AdminRole>("member");
  const [userSaving, setUserSaving] = useState<string | null>(null);
  const [issuedCredential, setIssuedCredential] = useState<
    (IssuedCredential & { displayName: string }) | null
  >(null);

  const loadAdmin = useCallback(async () => {
    setAdminLoading(true);
    setAdminError(null);
    try {
      const [nextAudit, nextPolicy, nextRetention, nextUsers] = await Promise.all([
        client.getAuditEvents(),
        client.getModelPolicy(),
        client.getRetentionPolicy(),
        client.listAdminUsers()
      ]);
      setAudit(nextAudit);
      setPolicy(nextPolicy);
      setRetention(nextRetention);
      setUsers(nextUsers);
    } catch (error) {
      setAdminError(error instanceof ApiError ? error : new ApiError("Unable to load admin data"));
    } finally {
      setAdminLoading(false);
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    setUsageLoading(true);
    Promise.all([client.getTokenBalance(), client.getTokenLedger()]).then(([nextBalance, nextLedger]) => {
      if (!mounted) return;
      setBalance(nextBalance);
      setLedger(nextLedger);
      setUsageLoading(false);
    });
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    void loadAdmin();
  }, [loadAdmin]);

  async function connectAdmin(event: FormEvent) {
    event.preventDefault();
    client.setAdminToken(tokenInput);
    setIssuedCredential(null);
    await loadAdmin();
    setTokenInput("");
  }

  async function createUser(event: FormEvent) {
    event.preventDefault();
    setAdminError(null);
    setUserSaving("new");
    try {
      const user = await client.createAdminUser({
        email: newEmail,
        displayName: newDisplayName,
        role: newRole
      });
      setUsers((current) => [...current, user].sort((a, b) => a.displayName.localeCompare(b.displayName)));
      setAudit(await client.getAuditEvents());
      setNewEmail("");
      setNewDisplayName("");
      setNewRole("member");
    } catch (error) {
      setAdminError(error instanceof ApiError ? error : new ApiError("Unable to create user"));
    } finally {
      setUserSaving(null);
    }
  }

  async function updateUser(user: AdminUser, changes: { role?: AdminRole; status?: "active" | "suspended" }) {
    setAdminError(null);
    setUserSaving(user.id);
    try {
      const updated = await client.updateAdminUser(user.id, changes);
      setUsers((current) => current.map((item) => item.id === user.id ? updated : item));
      setAudit(await client.getAuditEvents());
    } catch (error) {
      setAdminError(error instanceof ApiError ? error : new ApiError("Unable to update user"));
    } finally {
      setUserSaving(null);
    }
  }

  async function issueCredential(user: AdminUser) {
    setAdminError(null);
    setUserSaving(user.id);
    try {
      const credential = await client.issueAdminCredential(user.id, "Web console");
      setIssuedCredential({ ...credential, displayName: user.displayName });
      setAudit(await client.getAuditEvents());
    } catch (error) {
      setAdminError(error instanceof ApiError ? error : new ApiError("Unable to issue credential"));
    } finally {
      setUserSaving(null);
    }
  }

  async function revokeIssuedCredential() {
    if (!issuedCredential) return;
    setAdminError(null);
    try {
      await client.revokeAdminCredential(issuedCredential.id);
      setIssuedCredential(null);
      setAudit(await client.getAuditEvents());
    } catch (error) {
      setAdminError(error instanceof ApiError ? error : new ApiError("Unable to revoke credential"));
    }
  }

  return (
    <section aria-busy={adminLoading}>
      <div className="card admin-auth-card">
        <div>
          <p className="section-title">Admin access</p>
          <p className="admin-copy">
            Personal mode connects locally. Enterprise credentials stay in this page session and are never saved in browser storage.
          </p>
        </div>
        <form className="admin-auth-form" onSubmit={connectAdmin}>
          <label className="sr-only" htmlFor="admin-token">Admin bearer token</label>
          <input
            className="input"
            id="admin-token"
            type="password"
            autoComplete="off"
            value={tokenInput}
            onChange={(event) => setTokenInput(event.target.value)}
            placeholder="Enterprise bearer token"
          />
          <button className="button button--primary" type="submit" disabled={adminLoading}>
            {adminLoading ? "Connecting…" : "Connect"}
          </button>
        </form>
      </div>

      {adminError && (
        <div className="error-banner" role="alert">
          <strong>{adminError.status === 401 ? "Authentication required." : "Admin request failed."}</strong>{" "}
          {adminError.message}
        </div>
      )}

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <p className="section-title">Token usage</p>
        {usageLoading ? (
          <div className="empty-state">Loading usage…</div>
        ) : (
          <>
            <p className="list-item-title" style={{ marginTop: 0 }}>
              {balance ? `${balance.balance.toLocaleString()} ${balance.currency}` : "No balance available"}
            </p>
            <p className="section-title" style={{ marginTop: "1.25rem" }}>Recent ledger entries</p>
            {ledger.length === 0 ? (
              <div className="empty-state">No ledger entries yet.</div>
            ) : (
              <div className="table-scroll">
                <table className="table">
                  <thead><tr><th>Spend type</th><th>Delta</th><th>Balance after</th><th>Description</th><th>Created</th></tr></thead>
                  <tbody>{ledger.map((entry) => (
                    <tr key={entry.id}><td>{entry.spendType}</td><td>{entry.delta}</td><td>{entry.balanceAfter}</td><td>{entry.description}</td><td>{entry.createdAt}</td></tr>
                  ))}</tbody>
                </table>
              </div>
            )}
          </>
        )}
      </div>

      {!adminError && !adminLoading && (
        <>
          <div className="card" style={{ marginBottom: "1.5rem" }}>
            <div className="admin-section-heading">
              <div><p className="section-title">Users &amp; roles</p><p className="admin-copy">Manage organization access and issue revocable API credentials.</p></div>
              <span className="badge badge--muted">{users.length} users</span>
            </div>

            <form className="admin-user-form" onSubmit={createUser}>
              <label>Name<input className="input" value={newDisplayName} onChange={(event) => setNewDisplayName(event.target.value)} required /></label>
              <label>Email<input className="input" type="email" value={newEmail} onChange={(event) => setNewEmail(event.target.value)} required /></label>
              <label>Role<select className="input" value={newRole} onChange={(event) => setNewRole(event.target.value as AdminRole)}>{ROLE_OPTIONS.map((role) => <option key={role.value} value={role.value}>{role.label}</option>)}</select></label>
              <button className="button button--primary" type="submit" disabled={userSaving === "new"}>{userSaving === "new" ? "Adding…" : "Add user"}</button>
            </form>

            <div className="table-scroll">
              <table className="table">
                <thead><tr><th>User</th><th>Role</th><th>Status</th><th>Credential</th></tr></thead>
                <tbody>{users.map((user) => (
                  <tr key={user.id}>
                    <td><strong>{user.displayName}</strong><div className="list-item-meta">{user.email}</div></td>
                    <td><select className="input input--compact" aria-label={`Role for ${user.displayName}`} value={user.role} disabled={userSaving === user.id} onChange={(event) => void updateUser(user, { role: event.target.value as AdminRole })}>{ROLE_OPTIONS.map((role) => <option key={role.value} value={role.value}>{role.label}</option>)}</select></td>
                    <td><select className="input input--compact" aria-label={`Status for ${user.displayName}`} value={user.status} disabled={userSaving === user.id} onChange={(event) => void updateUser(user, { status: event.target.value as "active" | "suspended" })}><option value="active">Active</option><option value="suspended">Suspended</option></select></td>
                    <td><button className="button" type="button" disabled={userSaving === user.id || user.status !== "active"} onClick={() => void issueCredential(user)}>Issue token</button></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>

            {issuedCredential && (
              <div className="credential-panel" role="status">
                <div><strong>Token for {issuedCredential.displayName}</strong><p>Copy it now. It will not be shown again.</p></div>
                <code>{issuedCredential.token}</code>
                <button className="button button--danger" type="button" onClick={() => void revokeIssuedCredential()}>Revoke</button>
              </div>
            )}
          </div>

          <div className="card" style={{ marginBottom: "1.5rem" }}>
            <p className="section-title">Audit log</p>
            {audit.length === 0 ? <div className="empty-state">No audit events yet.</div> : (
              <div className="table-scroll"><table className="table"><thead><tr><th>Action</th><th>Actor</th><th>Target</th><th>Details</th><th>Created</th></tr></thead><tbody>{audit.map((event) => (
                <tr key={event.id}><td><span className="badge badge--muted">{event.action}</span></td><td>{event.actorId ?? "—"}</td><td>{event.targetId ?? "—"}</td><td>{Object.keys(event.metadata).length ? JSON.stringify(event.metadata) : "—"}</td><td>{event.createdAt}</td></tr>
              ))}</tbody></table></div>
            )}
          </div>

          <div className="admin-grid">
            <div className="card">
              <p className="section-title">Model routing</p>
              {policy && <div className="admin-stack"><span className="badge badge--muted">Answerer: {policy.answerer}</span><span className="badge badge--muted">ASR: {policy.asrAdapter}</span><span className="badge badge--muted">LLM: {policy.llmConfigured ? `configured (${policy.llmModel ?? "?"})` : "not configured"}</span></div>}
            </div>
            <div className="card">
              <p className="section-title">Retention policy</p>
              {retention && <div className="admin-stack"><span className="badge badge--muted">Audio: {retention.audioRetentionDays}d</span><span className="badge badge--muted">Transcripts: {retention.transcriptRetentionDays}d</span><span className="badge badge--muted">Memory: {retention.memoryRetentionDays}d</span><span className="badge badge--muted">Auto-delete: {retention.autoDeleteEnabled ? "on" : "off"}</span></div>}
            </div>
          </div>
        </>
      )}
    </section>
  );
}
