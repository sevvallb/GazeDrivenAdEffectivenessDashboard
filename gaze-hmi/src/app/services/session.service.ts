import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface GazePoint {
    x: number;
    y: number;
    timestamp: number;
}

export interface ScreenInfo {
    screen_width: number;
    screen_height: number;
    ad_width: number;
    ad_height: number;
    ad_position_x: number;
    ad_position_y: number;
}

export interface SessionCreate {
    ad_id: string;
    screen_info: ScreenInfo;
}

export interface Metrics {
    total_fixation_duration: number;
    avg_fixation_duration: number;
    fixation_count: number;
    saccade_count: number;
    heatmap_entropy: number;
    roi_interest_scores: Record<string, number>;
}

@Injectable({
    providedIn: 'root'
})
export class SessionService {
    // Assume backend is on localhost:8000 for now, or use environment if available
    private apiUrl = 'http://localhost:8000/api/sessions';

    constructor(private http: HttpClient) { }

    createSession(data: SessionCreate): Observable<{ session_id: string }> {
        return this.http.post<{ session_id: string }>(this.apiUrl, data);
    }

    processSession(sessionId: string, gazePoints: GazePoint[], heatmapImage: string): Observable<Metrics> {
        const payload = {
            gaze_points: gazePoints,
            heatmap_image: heatmapImage
        };
        return this.http.post<Metrics>(`${this.apiUrl}/${sessionId}/process`, payload);
    }

    getSessions(): Observable<any[]> {
        return this.http.get<any[]>(this.apiUrl);
    }

    getSession(sessionId: string): Observable<any> {
        return this.http.get<any>(`${this.apiUrl}/${sessionId}`);
    }

    deleteSession(sessionId: string): Observable<void> {
        return this.http.delete<void>(`${this.apiUrl}/${sessionId}`);
    }
}
