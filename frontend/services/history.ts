import api from './api';

export interface HistoryItem {
    id: number;
    title: string;
    type: 'youtube' | 'pdf';
    created_at: string;
    video_id?: string;
}

export const historyAPI = {
    getRecent: async (limit: number = 20) => {
        return api.get<HistoryItem[]>(`/api/history/recent?limit=${limit}`);
    },
};
