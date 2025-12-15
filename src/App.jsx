import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { LanguageProvider } from './contexts/LanguageContext';
import Login from './pages/Login';
import HomeDashboard from './pages/HomeDashboard';
import PoliciesUpload from './pages/PoliciesUpload';
import PoliciesCompare from './pages/PoliciesCompare';
import ChatARCA from './pages/ChatARCA';
import SettingsPage from './pages/SettingsPage';
import AgentsPage from './pages/AgentsPage';

function App() {
    return (
        <LanguageProvider>
            <Router>
                <Routes>
                    <Route path="/login" element={<Login />} />
                    <Route path="/dashboard" element={<HomeDashboard />} />
                    <Route path="/upload" element={<PoliciesUpload />} />
                    <Route path="/compare" element={<PoliciesCompare />} />
                    <Route path="/chat" element={<ChatARCA />} />
                    <Route path="/settings" element={<SettingsPage />} />
                    <Route path="/agents" element={<AgentsPage />} />
                    <Route path="/" element={<Navigate to="/login" replace />} />
                </Routes>
            </Router>
        </LanguageProvider>
    );
}

export default App;
