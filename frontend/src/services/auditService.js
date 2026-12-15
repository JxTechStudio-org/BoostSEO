
import axios from 'axios';

export const analyzeUrl = async (url) => {
    const response = await axios.get(
        `/api/analyze?url=${encodeURIComponent(url.trim())}`
    );

    return response.data;
};

export const downloadAuditPdf = async (reportId) => {
    const response = await axios.get(
        `/api/download-pdf?report_id=${encodeURIComponent(reportId)}`,
        { responseType: 'blob' }
    );

    return response;
};
