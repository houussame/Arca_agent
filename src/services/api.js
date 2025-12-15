export const API_BASE_URL = '/api';

export const fetchReport = async () => {
    try {
        const response = await fetch(`${API_BASE_URL}/report`);
        if (!response.ok) {
            throw new Error(`Error fetching report: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Failed to fetch report:", error);
        throw error;
    }
};

export const fetchRisks = async () => {
    try {
        const response = await fetch(`${API_BASE_URL}/risks`);
        if (!response.ok) {
            throw new Error(`Error fetching risks: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Failed to fetch risks:", error);
        throw error;
    }
};

export const uploadDocument = async (file) => {
    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE_URL}/agents/upload`, {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            throw new Error(`Error uploading file: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Failed to upload document:", error);
        throw error;
    }
};

export const runAgents = async () => {
    try {
        const response = await fetch(`${API_BASE_URL}/agents/run`, {
            method: 'POST',
        });

        if (!response.ok) {
            throw new Error(`Error running agents: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Failed to run agents:", error);
        throw error;
    }
};

export const getAgentStatus = async () => {
    try {
        const response = await fetch(`${API_BASE_URL}/agents/status`);
        if (!response.ok) {
            throw new Error(`Error fetching agent status: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Failed to fetch agent status:", error);
        throw error;
    }
};

export const sendChatMessage = async (message) => {
    try {
        const response = await fetch(`${API_BASE_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message }),
        });

        if (!response.ok) {
            throw new Error(`Error sending message: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Failed to send chat message:", error);
        throw error;
    }
};

export const getDashboardStats = async () => {
    try {
        const response = await fetch(`${API_BASE_URL}/dashboard/stats`);
        if (!response.ok) {
            throw new Error(`Error fetching dashboard stats: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error("Failed to fetch dashboard stats:", error);
        throw error;
    }
};

export const notifyUI = async (eventType, details) => {
    try {
        const response = await fetch(`${API_BASE_URL}/notify-ui-event`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ event: eventType, details: details }),
        });

        if (!response.ok) {
            console.warn(`Failed to notify UI event: ${response.statusText}`);
        }
    } catch (error) {
        console.error("Error triggering UI notification:", error);
    }
};

