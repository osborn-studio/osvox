import React, { useState } from "react";
import { SafeAreaView, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { StatusBar } from "expo-status-bar";

import CaptureScreen from "./src/screens/CaptureScreen";
import ConversationScreen from "./src/screens/ConversationScreen";
import MemoryScreen from "./src/screens/MemoryScreen";
import AgentsScreen from "./src/screens/AgentsScreen";
import { colors, spacing, typography } from "./src/theme";

type TabKey = "Converse" | "Capture" | "Memory" | "Agents";

const TABS: { key: TabKey; label: string; icon: string }[] = [
  { key: "Converse", label: "Converse", icon: "◎" },
  { key: "Capture", label: "Capture", icon: "●" },
  { key: "Memory", label: "Memory", icon: "⌘" },
  { key: "Agents", label: "Agents", icon: "✦" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("Converse");

  return (
    <SafeAreaView style={styles.root}>
      <StatusBar style="dark" />
      <View style={styles.screenArea}>
        {activeTab === "Converse" && <ConversationScreen />}
        {activeTab === "Capture" && <CaptureScreen />}
        {activeTab === "Memory" && <MemoryScreen />}
        {activeTab === "Agents" && <AgentsScreen />}
      </View>

      <View style={styles.tabBar}>
        {TABS.map((tab) => {
          const active = tab.key === activeTab;
          return (
            <TouchableOpacity
              key={tab.key}
              style={styles.tabButton}
              onPress={() => setActiveTab(tab.key)}
              accessibilityRole="tab"
              accessibilityState={{ selected: active }}
            >
              <Text style={[styles.tabIcon, active && styles.tabIconActive]}>
                {tab.icon}
              </Text>
              <Text style={[styles.tabLabel, active && styles.tabLabelActive]}>
                {tab.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.background,
  },
  screenArea: {
    flex: 1,
  },
  tabBar: {
    flexDirection: "row",
    borderTopWidth: 1,
    borderTopColor: colors.border,
    backgroundColor: colors.surface,
    paddingTop: spacing.sm,
    paddingBottom: spacing.sm,
  },
  tabButton: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    gap: 2,
  },
  tabIcon: {
    fontSize: 18,
    color: colors.textMuted,
  },
  tabIconActive: {
    color: colors.accent,
  },
  tabLabel: {
    ...typography.caption,
    color: colors.textMuted,
  },
  tabLabelActive: {
    color: colors.accent,
    fontWeight: "700",
  },
});
