import React, { useState } from "react";
import {
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from "react-native";

import {
  CaptureMode,
  CaptureSession,
  createCaptureSession,
  createPairingCode,
  PairingCode,
} from "../api/client";
import { colors, radius, spacing, typography } from "../theme";

const MODES: CaptureMode[] = ["MEETING", "TRANSLATION", "INTERVIEW", "IDEA"];
const LANGUAGES = ["Auto", "Chinese", "Japanese", "English"];
const DEVICES = ["Phone Mic", "Simulated VOXPIN"];

export default function CaptureScreen() {
  const [mode, setMode] = useState<CaptureMode>("MEETING");
  const [language, setLanguage] = useState("Auto");
  const [device, setDevice] = useState(DEVICES[0]);
  const [session, setSession] = useState<CaptureSession | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [pairing, setPairing] = useState<PairingCode | null>(null);
  const [isPairing, setIsPairing] = useState(false);

  const languageHintFor = (label: string) => {
    switch (label) {
      case "Chinese":
        return "zh";
      case "Japanese":
        return "ja";
      case "English":
        return "en";
      default:
        return "auto";
    }
  };

  const startSession = async (fixedMode?: CaptureMode) => {
    setIsStarting(true);
    try {
      const created = await createCaptureSession({
        mode: fixedMode ?? mode,
        languageHints: [languageHintFor(language)],
      });
      setSession(created);
    } finally {
      setIsStarting(false);
    }
  };

  const pairDevice = async () => {
    setIsPairing(true);
    try {
      const code = await createPairingCode();
      setPairing(code);
    } finally {
      setIsPairing(false);
    }
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
    >
      <Text style={styles.title}>Capture</Text>

      <View style={styles.recordArea}>
        <TouchableOpacity
          style={[styles.recordButton, session && styles.recordButtonActive]}
          onPress={() => (session ? setSession(null) : startSession())}
          disabled={isStarting}
          accessibilityRole="button"
          accessibilityLabel={session ? "Stop recording" : "Start recording"}
        >
          <Text style={styles.recordButtonLabel}>
            {isStarting ? "..." : session ? "STOP" : "REC"}
          </Text>
        </TouchableOpacity>

        {session ? (
          <View style={styles.statusPill}>
            <View style={styles.statusDot} />
            <Text style={styles.statusPillText}>
              {session.status} · {session.id}
            </Text>
          </View>
        ) : (
          <Text style={styles.hint}>Tap to start a capture session</Text>
        )}
      </View>

      <Section title="Mode">
        <ChipRow>
          {MODES.map((m) => (
            <Chip
              key={m}
              label={formatMode(m)}
              active={m === mode}
              onPress={() => setMode(m)}
            />
          ))}
        </ChipRow>
      </Section>

      <Section title="Language">
        <ChipRow>
          {LANGUAGES.map((l) => (
            <Chip
              key={l}
              label={l}
              active={l === language}
              onPress={() => setLanguage(l)}
            />
          ))}
        </ChipRow>
      </Section>

      <Section title="Device">
        <ChipRow>
          {DEVICES.map((d) => (
            <Chip
              key={d}
              label={d}
              active={d === device}
              onPress={() => setDevice(d)}
            />
          ))}
        </ChipRow>
      </Section>

      <TouchableOpacity
        style={styles.demoButton}
        onPress={() => startSession("MEETING")}
        disabled={isStarting}
      >
        <Text style={styles.demoButtonText}>Start demo session</Text>
      </TouchableOpacity>

      <View style={styles.divider} />

      <Section title="Hardware pairing">
        <TouchableOpacity
          style={styles.secondaryButton}
          onPress={pairDevice}
          disabled={isPairing}
        >
          <Text style={styles.secondaryButtonText}>
            {isPairing ? "Generating code..." : "Pair device"}
          </Text>
        </TouchableOpacity>

        {pairing && (
          <View style={styles.pairingCard}>
            <Text style={styles.pairingCode}>{pairing.code}</Text>
            <Text style={styles.pairingPayload}>{pairing.qrPayload}</Text>
            <Text style={styles.pairingExpiry}>
              Expires {new Date(pairing.expiresAt).toLocaleTimeString()}
            </Text>
          </View>
        )}
      </Section>

      <View style={styles.syncPill}>
        <Text style={styles.syncPillText}>Local · will sync</Text>
      </View>
    </ScrollView>
  );
}

function formatMode(mode: CaptureMode): string {
  return mode.charAt(0) + mode.slice(1).toLowerCase();
}

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <View style={styles.section}>
      <Text style={styles.sectionTitle}>{title}</Text>
      {children}
    </View>
  );
}

function ChipRow({ children }: { children: React.ReactNode }) {
  return <View style={styles.chipRow}>{children}</View>;
}

function Chip({
  label,
  active,
  onPress,
}: {
  label: string;
  active: boolean;
  onPress: () => void;
}) {
  return (
    <TouchableOpacity
      style={[styles.chip, active && styles.chipActive]}
      onPress={onPress}
    >
      <Text style={[styles.chipText, active && styles.chipTextActive]}>
        {label}
      </Text>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },
  content: {
    padding: spacing.lg,
    paddingBottom: spacing.xxl,
  },
  title: {
    ...typography.title,
    color: colors.textPrimary,
    marginBottom: spacing.lg,
  },
  recordArea: {
    alignItems: "center",
    marginBottom: spacing.xl,
  },
  recordButton: {
    width: 140,
    height: 140,
    borderRadius: radius.circle,
    backgroundColor: colors.danger,
    alignItems: "center",
    justifyContent: "center",
    shadowColor: "#000",
    shadowOpacity: 0.15,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 6 },
    elevation: 4,
  },
  recordButtonActive: {
    backgroundColor: colors.textPrimary,
  },
  recordButtonLabel: {
    color: "#FFFFFF",
    fontSize: 20,
    fontWeight: "700",
    letterSpacing: 1,
  },
  hint: {
    marginTop: spacing.md,
    color: colors.textSecondary,
    ...typography.body,
  },
  statusPill: {
    marginTop: spacing.md,
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: colors.accentSoft,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderRadius: radius.pill,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: radius.circle,
    backgroundColor: colors.danger,
    marginRight: spacing.sm,
  },
  statusPillText: {
    color: colors.accent,
    ...typography.caption,
  },
  section: {
    marginBottom: spacing.lg,
  },
  sectionTitle: {
    ...typography.heading,
    color: colors.textPrimary,
    marginBottom: spacing.sm,
  },
  chipRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: spacing.sm,
  },
  chip: {
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    borderRadius: radius.pill,
    backgroundColor: colors.chipBackground,
  },
  chipActive: {
    backgroundColor: colors.chipBackgroundActive,
  },
  chipText: {
    ...typography.body,
    color: colors.textPrimary,
  },
  chipTextActive: {
    color: colors.chipTextActive,
  },
  demoButton: {
    backgroundColor: colors.accent,
    borderRadius: radius.md,
    paddingVertical: spacing.md,
    alignItems: "center",
    marginBottom: spacing.lg,
  },
  demoButtonText: {
    color: "#FFFFFF",
    ...typography.heading,
  },
  divider: {
    height: 1,
    backgroundColor: colors.border,
    marginBottom: spacing.lg,
  },
  secondaryButton: {
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radius.md,
    paddingVertical: spacing.md,
    alignItems: "center",
    backgroundColor: colors.surface,
  },
  secondaryButtonText: {
    ...typography.body,
    color: colors.textPrimary,
    fontWeight: "600",
  },
  pairingCard: {
    marginTop: spacing.md,
    backgroundColor: colors.surface,
    borderRadius: radius.md,
    padding: spacing.md,
    borderWidth: 1,
    borderColor: colors.border,
  },
  pairingCode: {
    fontSize: 28,
    fontWeight: "700",
    letterSpacing: 4,
    color: colors.textPrimary,
    marginBottom: spacing.xs,
  },
  pairingPayload: {
    ...typography.caption,
    color: colors.textSecondary,
    marginBottom: spacing.xs,
  },
  pairingExpiry: {
    ...typography.caption,
    color: colors.textMuted,
  },
  syncPill: {
    alignSelf: "flex-start",
    backgroundColor: colors.chipBackground,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs,
    borderRadius: radius.pill,
    marginTop: spacing.sm,
  },
  syncPillText: {
    ...typography.caption,
    color: colors.textSecondary,
  },
});
