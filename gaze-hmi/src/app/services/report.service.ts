import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface EligibleAd {
    ad_id: string;
    session_count: number;
}

export interface EmailAddress {
    _id?: string;
    email: string;
    created_at?: string;
}

export interface ReportGenerationResponse {
    status: string;
    message: string;
    ad_id: string;
    session_count: number;
    target_email: string;
    report_text?: string;
    metrics_summary?: any;
    roi_summary?: any;
    note?: string;
}

@Injectable({
    providedIn: 'root'
})
export class ReportService {
    private apiUrl = 'http://localhost:8000/api/reports';

    constructor(private http: HttpClient) { }

    /**
     * Get list of ads with more than 30 sessions (eligible for ML report)
     */
    getEligibleAds(): Observable<EligibleAd[]> {
        return this.http.get<EligibleAd[]>(`${this.apiUrl}/eligible-ads`);
    }

    /**
     * Get all saved email addresses
     */
    getEmails(): Observable<EmailAddress[]> {
        return this.http.get<EmailAddress[]>(`${this.apiUrl}/emails`);
    }

    /**
     * Save a new email address
     */
    saveEmail(email: string): Observable<EmailAddress> {
        return this.http.post<EmailAddress>(`${this.apiUrl}/emails`, { email });
    }

    /**
     * Delete an email address
     */
    deleteEmail(emailId: string): Observable<void> {
        return this.http.delete<void>(`${this.apiUrl}/emails/${emailId}`);
    }

    /**
     * Generate ML report for an ad (placeholder - not yet implemented on backend)
     */
    generateReport(adId: string, email: string): Observable<ReportGenerationResponse> {
        return this.http.post<ReportGenerationResponse>(
            `${this.apiUrl}/generate`,
            { email, ad_id: adId }
        );
    }

    /**
     * Get the latest saved report for an ad
     */
    getLatestReport(adId: string): Observable<any> {
        return this.http.get<any>(`${this.apiUrl}/latest`, {
            params: { ad_id: adId }
        });
    }
}
