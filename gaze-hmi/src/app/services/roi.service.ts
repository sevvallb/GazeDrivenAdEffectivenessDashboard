import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface ROI {
    name: string;
    x: number;      // Normalized 0-1
    y: number;      // Normalized 0-1
    width: number;  // Normalized 0-1
    height: number; // Normalized 0-1
}

export interface AdROI {
    ad_id: string;
    rois: ROI[];
}

@Injectable({
    providedIn: 'root'
})
export class RoiService {
    private apiUrl = 'http://localhost:8000/api/rois';

    constructor(private http: HttpClient) { }

    getAdROIs(adId: string): Observable<AdROI> {
        // URL encode the ad_id since it contains slashes
        const encodedAdId = encodeURIComponent(adId);
        return this.http.get<AdROI>(`${this.apiUrl}/${encodedAdId}`);
    }

    setAdROIs(adId: string, rois: ROI[]): Observable<AdROI> {
        const encodedAdId = encodeURIComponent(adId);
        return this.http.put<AdROI>(`${this.apiUrl}/${encodedAdId}`, rois);
    }

    deleteAdROIs(adId: string): Observable<void> {
        const encodedAdId = encodeURIComponent(adId);
        return this.http.delete<void>(`${this.apiUrl}/${encodedAdId}`);
    }

    getAllAdROIs(): Observable<AdROI[]> {
        return this.http.get<AdROI[]>(this.apiUrl);
    }
}
