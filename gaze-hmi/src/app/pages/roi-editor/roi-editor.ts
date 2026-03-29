import { Component, OnInit, ElementRef, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { RoiService, ROI, AdROI } from '../../services/roi.service';

@Component({
    selector: 'app-roi-editor',
    standalone: true,
    imports: [CommonModule, FormsModule],
    templateUrl: './roi-editor.html',
    styleUrls: ['./roi-editor.css']
})
export class RoiEditorComponent implements OnInit {
    availableAds = [
        { name: 'Advertisement 1', path: '/ads/ad.jpeg' },
        { name: 'Dubai Ad', path: '/ads/du.jpeg' },
        { name: 'Honda Ad', path: '/ads/honda.jpeg' },
        { name: 'McDonald\'s Ad', path: '/ads/mcDonalds.jpeg' },
        { name: 'No Sporlas Ad', path: '/ads/nosporlas.jpeg' }
    ];

    selectedAd: string | null = null;
    rois: ROI[] = [];
    isDrawing = false;
    startX = 0;
    startY = 0;
    currentRect = { x: 0, y: 0, width: 0, height: 0 };
    newRoiName = '';
    showNameModal = false;
    isSaving = false;
    message = '';

    @ViewChild('adImage') adImage!: ElementRef<HTMLImageElement>;
    @ViewChild('drawingCanvas') drawingCanvas!: ElementRef<HTMLCanvasElement>;

    constructor(
        private roiService: RoiService,
        private router: Router
    ) { }

    ngOnInit() { }

    goBack() {
        this.router.navigate(['/main']);
    }

    selectAd(adPath: string) {
        this.selectedAd = adPath;
        this.rois = [];
        this.message = '';

        // Load existing ROIs for this ad
        this.roiService.getAdROIs(adPath).subscribe({
            next: (adRoi) => {
                this.rois = adRoi.rois || [];
                setTimeout(() => this.drawROIs(), 100);
            },
            error: (err) => console.error('Failed to load ROIs:', err)
        });
    }

    onImageLoad() {
        this.setupCanvas();
        this.drawROIs();
    }

    setupCanvas() {
        if (!this.adImage || !this.drawingCanvas) return;

        const img = this.adImage.nativeElement;
        const canvas = this.drawingCanvas.nativeElement;

        canvas.width = img.width;
        canvas.height = img.height;
    }

    drawROIs() {
        if (!this.drawingCanvas || !this.adImage) return;

        const canvas = this.drawingCanvas.nativeElement;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const img = this.adImage.nativeElement;

        // Clear canvas
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        // Draw each ROI
        this.rois.forEach((roi, index) => {
            const x = roi.x * img.width;
            const y = roi.y * img.height;
            const w = roi.width * img.width;
            const h = roi.height * img.height;

            // Draw rectangle
            ctx.strokeStyle = this.getColor(index);
            ctx.lineWidth = 3;
            ctx.strokeRect(x, y, w, h);

            // Draw label
            ctx.fillStyle = this.getColor(index);
            ctx.font = 'bold 14px Arial';
            ctx.fillRect(x, y - 20, ctx.measureText(roi.name).width + 10, 20);
            ctx.fillStyle = '#fff';
            ctx.fillText(roi.name, x + 5, y - 5);
        });
    }

    getColor(index: number): string {
        const colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD', '#98D8C8'];
        return colors[index % colors.length];
    }

    onMouseDown(event: MouseEvent) {
        if (!this.selectedAd) return;

        this.isDrawing = true;
        const rect = (event.target as HTMLElement).getBoundingClientRect();
        this.startX = event.clientX - rect.left;
        this.startY = event.clientY - rect.top;
    }

    onMouseMove(event: MouseEvent) {
        if (!this.isDrawing || !this.drawingCanvas) return;

        const canvas = this.drawingCanvas.nativeElement;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        const rect = canvas.getBoundingClientRect();
        const currentX = event.clientX - rect.left;
        const currentY = event.clientY - rect.top;

        // Clear and redraw
        this.drawROIs();

        // Draw current selection
        const x = Math.min(this.startX, currentX);
        const y = Math.min(this.startY, currentY);
        const w = Math.abs(currentX - this.startX);
        const h = Math.abs(currentY - this.startY);

        ctx.strokeStyle = '#FFD700';
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 5]);
        ctx.strokeRect(x, y, w, h);
        ctx.setLineDash([]);

        this.currentRect = { x, y, width: w, height: h };
    }

    onMouseUp(event: MouseEvent) {
        if (!this.isDrawing) return;
        this.isDrawing = false;

        // Minimum size check
        if (this.currentRect.width > 20 && this.currentRect.height > 20) {
            this.showNameModal = true;
            this.newRoiName = `ROI ${this.rois.length + 1}`;
        }
    }

    confirmRoi() {
        if (!this.newRoiName.trim() || !this.adImage) return;

        const img = this.adImage.nativeElement;

        // Convert to normalized coordinates
        const roi: ROI = {
            name: this.newRoiName.trim(),
            x: this.currentRect.x / img.width,
            y: this.currentRect.y / img.height,
            width: this.currentRect.width / img.width,
            height: this.currentRect.height / img.height
        };

        this.rois.push(roi);
        this.showNameModal = false;
        this.newRoiName = '';
        this.drawROIs();
    }

    cancelRoi() {
        this.showNameModal = false;
        this.newRoiName = '';
        this.drawROIs();
    }

    removeRoi(index: number) {
        this.rois.splice(index, 1);
        this.drawROIs();
    }

    saveROIs() {
        if (!this.selectedAd) return;

        this.isSaving = true;
        this.roiService.setAdROIs(this.selectedAd, this.rois).subscribe({
            next: () => {
                this.message = '✅ ROIs saved successfully!';
                this.isSaving = false;
                setTimeout(() => this.message = '', 3000);
            },
            error: (err) => {
                this.message = '❌ Failed to save ROIs';
                this.isSaving = false;
                console.error(err);
            }
        });
    }

    clearAllROIs() {
        this.rois = [];
        this.drawROIs();
    }
}
