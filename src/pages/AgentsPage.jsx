import { useState, useEffect } from 'react';
import { Upload, Play, CheckCircle, XCircle, Loader, FileText } from 'lucide-react';
import { uploadDocument, runAgents, getAgentStatus, fetchReport } from '../services/api';

export default function AgentsPage() {
    const [selectedFile, setSelectedFile] = useState(null);
    const [uploadStatus, setUploadStatus] = useState('');
    const [agentStatus, setAgentStatus] = useState({ status: 'idle', message: '', error: null });
    const [finalReport, setFinalReport] = useState(null);
    const [isPolling, setIsPolling] = useState(false);

    // Poll agent status when running
    useEffect(() => {
        let interval;
        if (isPolling) {
            interval = setInterval(async () => {
                try {
                    const status = await getAgentStatus();
                    setAgentStatus(status);

                    if (status.status === 'completed') {
                        setIsPolling(false);
                        // Fetch the final report
                        const report = await fetchReport();
                        setFinalReport(report);
                    } else if (status.status === 'error') {
                        setIsPolling(false);
                    }
                } catch (error) {
                    console.error('Error polling status:', error);
                }
            }, 2000);
        }
        return () => clearInterval(interval);
    }, [isPolling]);

    const handleFileChange = (e) => {
        setSelectedFile(e.target.files[0]);
        setUploadStatus('');
    };

    const handleUpload = async () => {
        if (!selectedFile) {
            setUploadStatus('Please select a file first');
            return;
        }

        try {
            setUploadStatus('Uploading...');
            await uploadDocument(selectedFile);
            setUploadStatus('File uploaded successfully!');
        } catch (error) {
            setUploadStatus(`Upload failed: ${error.message}`);
        }
    };

    const handleRunAgents = async () => {
        try {
            setAgentStatus({ status: 'starting', message: 'Starting agents...', error: null });
            await runAgents();
            setIsPolling(true);
        } catch (error) {
            setAgentStatus({ status: 'error', message: 'Failed to start agents', error: error.message });
        }
    };

    const getStatusIcon = () => {
        switch (agentStatus.status) {
            case 'running':
            case 'starting':
                return <Loader className="w-6 h-6 text-blue-500 animate-spin" />;
            case 'completed':
                return <CheckCircle className="w-6 h-6 text-green-500" />;
            case 'error':
                return <XCircle className="w-6 h-6 text-red-500" />;
            default:
                return null;
        }
    };

    return (
        <div className="p-6 max-w-6xl mx-auto">
            <h1 className="text-3xl font-bold text-slate-900 mb-6">Agent Workflow Testing</h1>

            {/* File Upload Section */}
            <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                    <Upload className="w-5 h-5" />
                    Upload Documents
                </h2>

                <div className="space-y-4">
                    <input
                        type="file"
                        onChange={handleFileChange}
                        className="block w-full text-sm text-slate-500
                            file:mr-4 file:py-2 file:px-4
                            file:rounded-lg file:border-0
                            file:text-sm file:font-semibold
                            file:bg-arca-50 file:text-arca-700
                            hover:file:bg-arca-100 cursor-pointer"
                    />

                    {selectedFile && (
                        <div className="flex items-center gap-2 text-sm text-slate-600">
                            <FileText className="w-4 h-4" />
                            {selectedFile.name}
                        </div>
                    )}

                    <button
                        onClick={handleUpload}
                        disabled={!selectedFile}
                        className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        Upload File
                    </button>

                    {uploadStatus && (
                        <p className={`text-sm ${uploadStatus.includes('success') ? 'text-green-600' : 'text-red-600'}`}>
                            {uploadStatus}
                        </p>
                    )}
                </div>
            </div>

            {/* Run Agents Section */}
            <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                    <Play className="w-5 h-5" />
                    Execute Agent Workflow
                </h2>

                <button
                    onClick={handleRunAgents}
                    disabled={agentStatus.status === 'running' || agentStatus.status === 'starting'}
                    className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
                >
                    Run Agents
                </button>
            </div>

            {/* Status Display */}
            {agentStatus.status !== 'idle' && (
                <div className="bg-white rounded-lg shadow-md p-6 mb-6">
                    <h2 className="text-xl font-semibold mb-4">Execution Status</h2>

                    <div className="flex items-center gap-3 mb-3">
                        {getStatusIcon()}
                        <div>
                            <p className="font-medium capitalize">{agentStatus.status}</p>
                            <p className="text-sm text-slate-600">{agentStatus.message}</p>
                        </div>
                    </div>

                    {agentStatus.error && (
                        <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
                            <p className="text-sm text-red-800 font-mono">{agentStatus.error}</p>
                        </div>
                    )}
                </div>
            )}

            {/* Final Report Display */}
            {finalReport && (
                <div className="bg-white rounded-lg shadow-md p-6">
                    <h2 className="text-xl font-semibold mb-4">Final Report</h2>

                    <div className="space-y-4">
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <p className="text-sm text-slate-600">Regulation ID</p>
                                <p className="font-medium">{finalReport.regulation_id}</p>
                            </div>
                            <div>
                                <p className="text-sm text-slate-600">Date Processed</p>
                                <p className="font-medium">{finalReport.date_processed}</p>
                            </div>
                            <div>
                                <p className="text-sm text-slate-600">Total Risks</p>
                                <p className="font-medium text-red-600">{finalReport.total_risks_flagged}</p>
                            </div>
                        </div>

                        <div>
                            <p className="text-sm text-slate-600 mb-2">Recommendation</p>
                            <p className="p-3 bg-slate-50 rounded-lg">{finalReport.recommendation}</p>
                        </div>

                        <div>
                            <p className="text-sm text-slate-600 mb-2">Risks Detected</p>
                            <div className="space-y-2 max-h-96 overflow-y-auto">
                                {finalReport.risks?.map((risk, idx) => (
                                    <div key={idx} className="p-4 border border-slate-200 rounded-lg">
                                        <div className="flex items-center gap-2 mb-2">
                                            <span className={`px-2 py-1 text-xs font-semibold rounded ${risk.severity === 'HIGH' ? 'bg-red-100 text-red-800' :
                                                    risk.severity === 'MEDIUM' ? 'bg-yellow-100 text-yellow-800' :
                                                        'bg-blue-100 text-blue-800'
                                                }`}>
                                                {risk.severity}
                                            </span>
                                            <span className="text-sm font-medium">{risk.policy_id}</span>
                                        </div>
                                        <p className="text-sm text-slate-700">{risk.divergence_summary}</p>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
