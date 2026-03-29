import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { ReportService, EligibleAd, EmailAddress } from '../../services/report.service';

@Component({
  selector: 'app-ml',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './ml.html',
  styleUrl: './ml.css',
})
export class Ml implements OnInit {
  eligibleAds: EligibleAd[] = [];
  savedEmails: EmailAddress[] = [];
  selectedAd: EligibleAd | null = null;
  newEmail: string = '';
  selectedEmail: string = '';

  isLoading: boolean = false;
  isGenerating: boolean = false;
  errorMessage: string = '';
  successMessage: string = '';
  reportText: string = '';
  savedReportText: string = '';
  savedReportDate: string = '';

  constructor(
    private reportService: ReportService,
    private router: Router
  ) { }

  ngOnInit(): void {
    this.loadEligibleAds();
    this.loadSavedEmails();
  }

  loadEligibleAds(): void {
    this.isLoading = true;
    this.reportService.getEligibleAds().subscribe({
      next: (ads) => {
        this.eligibleAds = ads;
        this.isLoading = false;
      },
      error: (err) => {
        this.errorMessage = 'Failed to load eligible ads';
        this.isLoading = false;
        console.error(err);
      }
    });
  }

  loadSavedEmails(): void {
    this.reportService.getEmails().subscribe({
      next: (emails) => {
        this.savedEmails = emails;
      },
      error: (err) => {
        console.error('Failed to load emails:', err);
      }
    });
  }

  selectAd(ad: EligibleAd): void {
    this.selectedAd = ad;
    this.errorMessage = '';
    this.successMessage = '';
    this.reportText = '';
    this.savedReportText = '';
    this.savedReportDate = '';

    // Load saved report for this ad
    this.reportService.getLatestReport(ad.ad_id).subscribe({
      next: (report) => {
        this.savedReportText = report.report_text || '';
        this.savedReportDate = report.created_at || '';
      },
      error: () => {
        // No saved report - that's fine
      }
    });
  }

  selectSavedEmail(email: EmailAddress): void {
    this.selectedEmail = email.email;
    this.newEmail = email.email;
  }

  saveNewEmail(): void {
    if (!this.newEmail || !this.newEmail.includes('@')) {
      this.errorMessage = 'Please enter a valid email address';
      return;
    }

    this.reportService.saveEmail(this.newEmail).subscribe({
      next: (savedEmail) => {
        // Add to list if not already present
        if (!this.savedEmails.find(e => e.email === savedEmail.email)) {
          this.savedEmails.unshift(savedEmail);
        }
        this.selectedEmail = savedEmail.email;
        this.successMessage = 'Email saved successfully';
        this.errorMessage = '';
      },
      error: (err) => {
        this.errorMessage = 'Failed to save email';
        console.error(err);
      }
    });
  }

  deleteEmail(email: EmailAddress): void {
    if (!email._id) return;

    this.reportService.deleteEmail(email._id).subscribe({
      next: () => {
        this.savedEmails = this.savedEmails.filter(e => e._id !== email._id);
        if (this.selectedEmail === email.email) {
          this.selectedEmail = '';
          this.newEmail = '';
        }
      },
      error: (err) => {
        this.errorMessage = 'Failed to delete email';
        console.error(err);
      }
    });
  }

  generateReport(): void {
    if (!this.selectedAd) {
      this.errorMessage = 'Please select an ad first';
      return;
    }

    const targetEmail = this.newEmail || this.selectedEmail;
    if (!targetEmail || !targetEmail.includes('@')) {
      this.errorMessage = 'Please enter or select a valid email address';
      return;
    }

    this.isGenerating = true;
    this.errorMessage = '';
    this.successMessage = '';
    this.reportText = '';

    this.reportService.generateReport(this.selectedAd.ad_id, targetEmail).subscribe({
      next: (response) => {
        this.successMessage = response.message;
        this.reportText = response.report_text || '';
        this.isGenerating = false;
      },
      error: (err) => {
        this.errorMessage = err.error?.detail || 'Failed to generate report';
        this.isGenerating = false;
        console.error(err);
      }
    });
  }

  goBack(): void {
    this.router.navigate(['/main']);
  }

  downloadPdf(text: string): void {
    // Open a print-friendly window with the report
    const printWindow = window.open('', '_blank');
    if (!printWindow) return;

    const adId = this.selectedAd?.ad_id || 'report';
    printWindow.document.write(`
      <html>
      <head>
        <title>AI Rapor - ${adId}</title>
        <style>
          body { font-family: Arial, sans-serif; line-height: 1.8; color: #333; max-width: 800px; margin: 0 auto; padding: 40px; }
          h1 { color: #1a1a2e; border-bottom: 2px solid #00d4ff; padding-bottom: 10px; }
          .meta { color: #666; font-size: 14px; margin-bottom: 20px; }
          .content { white-space: pre-wrap; font-size: 15px; }
          @media print { body { padding: 20px; } }
        </style>
      </head>
      <body>
        <h1>AI Reklam Analiz Raporu</h1>
        <div class="meta">Reklam: ${adId} | Oturum: ${this.selectedAd?.session_count || ''}</div>
        <div class="content">${text}</div>
      </body>
      </html>
    `);
    printWindow.document.close();
    printWindow.print();
  }
}

