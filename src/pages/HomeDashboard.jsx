import React, { useState, useEffect } from 'react';
import { AlertTriangle, Clock, FileText } from 'lucide-react';
import DashboardLayout from '../layouts/DashboardLayout';
import { notifyUI } from '../services/api';

const HomeDashboard = () => {
    const [stats, setStats] = useState({
        totalPolicies: 0,
        conflicts: 0,
        lastAnalysis: 'No Analysis Yet'
    });
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchDashboardStats();
        // Refresh stats every 30 seconds
        const interval = setInterval(fetchDashboardStats, 30000);
        return () => clearInterval(interval);
    }, []);

    const fetchDashboardStats = async () => {
        try {
            const response = await fetch('/api/dashboard/stats');
            if (response.ok) {
                const data = await response.json();
                setStats(data);
            }
        } catch (error) {
            console.error('Failed to fetch dashboard stats:', error);
        } finally {
            setLoading(false);
        }
    };

    return (
        <DashboardLayout>
            <div className="space-y-8 max-w-7xl mx-auto">
                {/* Welcome Banner */}
                <div className="bg-gradient-to-r from-slate-900 to-slate-800 rounded-2xl p-8 text-white shadow-xl relative overflow-hidden">
                    <div className="relative z-10">
                        <h2 className="text-3xl font-bold mb-2">Welcome to ARCA Compliance Agent</h2>
                        <p className="text-slate-300 max-w-2xl">
                            Your automated auditing assistant is ready. {stats.total_policies} policies loaded and ready for analysis.
                        </p>
                        <button
                            onClick={() => {
                                notifyUI('ui_action', 'User clicked Start New Audit');
                                window.location.href = '/agents';
                            }}
                            className="mt-6 px-4 py-2 bg-arca-600 hover:bg-arca-500 rounded-lg font-medium text-sm transition-colors shadow-lg hover:shadow-arca-500/25"
                        >
                            Start New Audit
                        </button>
                    </div>
                    <div className="absolute top-0 right-0 w-64 h-64 bg-arca-500/20 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2"></div>
                </div>

                {/* KPIs - Real Data */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <KpiCard
                        title="Total Policies Loaded"
                        value={loading ? "..." : stats.totalPolicies.toString()}
                        trend={`${stats.totalPolicies} documents available`}
                        icon={FileText}
                        color="text-blue-600"
                        bg="bg-blue-50"
                    />
                    <KpiCard
                        title="Conflicts Detected"
                        value={loading ? "..." : stats.conflicts.toString()}
                        trend={stats.conflicts > 0 ? `${stats.conflicts} issues found` : "No conflicts detected"}
                        icon={AlertTriangle}
                        color="text-amber-600"
                        bg="bg-amber-50"
                    />
                    <KpiCard
                        title="Last Analysis"
                        value={loading ? "..." : (stats.lastAnalysis === "No Analysis Yet" ? "Never" : new Date(stats.lastAnalysis).toLocaleString())}
                        trend={stats.conflicts > 0 ? `${stats.conflicts} conflicts detected` : "System ready"}
                        icon={Clock}
                        color="text-emerald-600"
                        bg="bg-emerald-50"
                    />
                </div>

                {/* Recent Activity Section */}
                <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm min-h-[300px]">
                    <h3 className="text-lg font-semibold text-slate-800 mb-4">Recent Audit Activity</h3>
                    <div className="flex flex-col items-center justify-center h-48 text-slate-400">
                        <p className="text-sm">
                            {stats.agent_status === 'running' ? '🔄 Agent workflow in progress...' :
                                stats.agent_status === 'completed' ? '✅ Last audit completed successfully' :
                                    stats.agent_status === 'error' ? '❌ Last audit encountered an error' :
                                        '📊 Run agents to see activity timeline'}
                        </p>
                        {stats.agent_message && stats.agent_status !== 'idle' && (
                            <p className="text-xs mt-2 text-slate-500">{stats.agent_message}</p>
                        )}
                    </div>
                </div>
            </div>
        </DashboardLayout>
    );
};

const KpiCard = ({ title, value, trend, icon: Icon, color, bg }) => (
    <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm hover:shadow-md transition-shadow group cursor-default">
        <div className="flex justify-between items-start mb-4">
            <div className={`p-3 rounded-lg ${bg} group-hover:scale-110 transition-transform`}>
                <Icon className={`w-6 h-6 ${color}`} />
            </div>
            <span className="text-xs font-medium text-slate-400 bg-slate-50 px-2 py-1 rounded-full border border-slate-100">Live</span>
        </div>
        <div>
            <h3 className="text-slate-500 text-sm font-medium mb-1">{title}</h3>
            <div className="text-2xl font-bold text-slate-900 mb-1">{value}</div>
            <p className="text-xs text-slate-500">{trend}</p>
        </div>
    </div>
);

export default HomeDashboard;
