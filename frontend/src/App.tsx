import { Routes, Route, Navigate } from "react-router-dom";
import Layout from "./components/Layout";
import Landing from "./pages/Landing";
import Dashboard from "./pages/Dashboard";
import UploadCenter from "./pages/UploadCenter";
import PlantGPT from "./pages/PlantGPT";
import KnowledgeGraph from "./pages/KnowledgeGraph";
import MaintenanceCenter from "./pages/MaintenanceCenter";
import ComplianceCenter from "./pages/ComplianceCenter";
import IncidentAnalyzer from "./pages/IncidentAnalyzer";
import DigitalTwin from "./pages/DigitalTwin";
import TimelineExplorer from "./pages/TimelineExplorer";
import FailureSimulator from "./pages/FailureSimulator";
import LessonsLearned from "./pages/LessonsLearned";
import ExecutiveDashboard from "./pages/ExecutiveDashboard";
import AgenticWorkflows from "./pages/AgenticWorkflows";
import RegisterOrganizationPage from "./pages/RegisterOrganizationPage";
import LoginPage from "./pages/LoginPage";
import AdminPage from "./pages/AdminPage";
import RequireAuth from "./components/RequireAuth";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/register" element={<RegisterOrganizationPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Layout />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/upload" element={<UploadCenter />} />
        <Route path="/plantgpt" element={<PlantGPT />} />
        <Route path="/graph" element={<KnowledgeGraph />} />
        <Route path="/maintenance" element={<MaintenanceCenter />} />
        <Route path="/compliance" element={<ComplianceCenter />} />
        <Route path="/incidents" element={<IncidentAnalyzer />} />
        <Route path="/twin" element={<DigitalTwin />} />
        <Route path="/timeline" element={<TimelineExplorer />} />
        <Route path="/simulator" element={<FailureSimulator />} />
        <Route path="/lessons" element={<LessonsLearned />} />
        <Route path="/workflows" element={<AgenticWorkflows />} />
        <Route path="/executive" element={<ExecutiveDashboard />} />
        <Route element={<RequireAuth />}>
          <Route path="/admin" element={<AdminPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
