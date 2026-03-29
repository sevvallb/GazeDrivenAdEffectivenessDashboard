import { Component, Inject, PLATFORM_ID, AfterViewInit, NgZone } from '@angular/core';
import { CommonModule, isPlatformBrowser } from '@angular/common';
import { Router } from '@angular/router';
import { SessionService, GazePoint, SessionCreate } from '../../services/session.service';

declare var webgazer: any;
declare var h337: any;

@Component({
  selector: 'app-heatmap',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './heatmap.html',
  styleUrls: ['./heatmap.css']
})
export class HeatmapComponent implements AfterViewInit {
  availableAds = [
    { name: 'Advertisement 1', path: '/ads/ad.jpeg' },
    { name: 'Dubai Ad', path: '/ads/du.jpeg' },
    { name: 'Honda Ad', path: '/ads/honda.jpeg' },
    { name: 'McDonald\'s Ad', path: '/ads/mcDonalds.jpeg' },
    { name: 'No Sporlas Ad', path: '/ads/nosporlas.jpeg' }
  ];
  selectedAd: string | null = null;
  isGenerating = false;
  showMessage = false;
  heatmapInstance: any;
  timerRef: any;
  gazeLogs: string = "timestamp,x,y\n";

  // New properties for backend session
  currentSessionId: string | null = null;
  collectedGazePoints: GazePoint[] = [];

  saveGazePoint(line: string) {
    this.gazeLogs += line;
  }

  constructor(
    private router: Router,
    private sessionService: SessionService,
    @Inject(PLATFORM_ID) private platformId: Object,
    private zone: NgZone
  ) { }

  private loadScript(src: string): Promise<void> {
    return new Promise((resolve, reject) => {
      if (document.querySelector(`script[src="${src}"]`)) {
        resolve(); // already loaded
        return;
      }
      const script = document.createElement('script');
      script.src = src;
      script.async = true;
      script.onload = () => resolve();
      script.onerror = () => reject(`Failed to load ${src}`);
      document.body.appendChild(script);
    });
  }

  async ngAfterViewInit() {
    if (!isPlatformBrowser(this.platformId)) return;

    await this.loadScript('/js/heatmap.min.js');
    await this.loadScript('/js/webgazer.min.js');
    console.log('✅ External scripts loaded.');

    const hasCalibration = sessionStorage.getItem('calibrated') === 'true';

    if (!hasCalibration) {
      console.warn('⚠️ No calibration found for this tab. Redirecting to /calibration');
      this.router.navigate(['/calibration']);
      return;
    }

    try {
      await webgazer.setRegression('ridge')
        .saveDataAcrossSessions(true)
        .begin();

      webgazer.showVideoPreview(false)
        .showPredictionPoints(false)
        .applyKalmanFilter(true);

      // IMPORTANT: Stop using mouse as training data — use only eye tracking
      webgazer.removeMouseEventListeners();

      console.log('🎯 WebGazer started with stored calibration model (mouse events disabled).');
    } catch (err) {
      console.error('❌ Failed to start WebGazer on heatmap page:', err);
    }
  }

  selectAd(adPath: string): void {
    this.selectedAd = adPath;
    if (this.zone) this.zone.run(() => this.startHeatmap());
    else this.startHeatmap();
  }

  startHeatmap(): void {
    this.isGenerating = true;
    this.showMessage = false;
    this.collectedGazePoints = []; // Reset points
    this.gazeLogs = "timestamp,x,y\n";

    // If WebGazer is paused, resume it
    if (typeof webgazer !== 'undefined') {
      try {
        webgazer.resume();   // activate gaze tracking
        console.log('🔁 WebGazer resumed for new heatmap session.');
      } catch (e) {
        console.warn('⚠️ WebGazer resume failed, retrying begin()...');
        webgazer.begin();
      }
    }

    setTimeout(() => {
      const container = document.getElementById('heatmapContainer');
      const adImg = document.getElementById('ad-image') as HTMLImageElement;
      if (!container || !adImg) {
        console.error('❌ Missing container or ad image');
        return;
      }

      // Create session with actual ad dimensions
      const rect = adImg.getBoundingClientRect();
      const screenInfo = {
        screen_width: window.innerWidth,
        screen_height: window.innerHeight,
        ad_width: rect.width,
        ad_height: rect.height,
        ad_position_x: rect.left,
        ad_position_y: rect.top
      };

      console.log('📐 Ad dimensions:', screenInfo);

      const sessionData: SessionCreate = {
        ad_id: this.selectedAd || 'unknown_ad',
        screen_info: screenInfo
      };

      this.sessionService.createSession(sessionData).subscribe({
        next: (res) => {
          this.currentSessionId = res.session_id;
          console.log('✅ Session created:', this.currentSessionId);
        },
        error: (err) => console.error('❌ Failed to create session:', err)
      });

      this.heatmapInstance = h337.create({
        container,
        radius: 30,
        maxOpacity: 0.6,
        minOpacity: 0,
        blur: 0.85
      });

      let pointCount = 0;
      webgazer.setGazeListener((data: any) => {
        if (data && this.isGenerating) {
          this.heatmapInstance.addData({ x: data.x, y: data.y, value: 1 });
          const timestamp = Date.now();
          const log = `${timestamp},${data.x.toFixed(2)},${data.y.toFixed(2)}\n`;
          this.saveGazePoint(log);

          // Collect for backend
          this.collectedGazePoints.push({
            x: data.x,
            y: data.y,
            timestamp: timestamp
          });
        }
      });

      this.timerRef = setTimeout(
        () => this.zone.run(() => this.stopHeatmap()),
        10000
      );
    }, 300);
  }


  async stopHeatmap(): Promise<void> {
    if (!this.isGenerating) return;
    this.isGenerating = false;

    console.log('🛑 Stopping heatmap...');

    const adImg = document.getElementById('ad-image') as HTMLImageElement;
    const hmCanvas = document.querySelector('#heatmapContainer canvas') as HTMLCanvasElement;

    if (!adImg || !hmCanvas) {
      console.error('❌ Missing ad image or heatmap canvas for export.');
      // Even if visualization fails, we should try to send what points we have? 
      // Or just return. For now let's just pause.
      if (typeof webgazer !== 'undefined') webgazer.pause();
      this.showMessage = true;
      return;
    }

    // --- Restore Canvas Generation Logic ---
    const w = adImg.naturalWidth;
    const h = adImg.naturalHeight;

    // Get the displayed dimensions of the image
    const displayedWidth = adImg.width;
    const displayedHeight = adImg.height;

    // Get the bounding rectangle of the image element
    const imgRect = adImg.getBoundingClientRect();

    // Calculate the actual displayed size considering object-fit: contain
    const imgAspect = w / h;
    const containerAspect = imgRect.width / imgRect.height;

    let actualDisplayWidth: number;
    let actualDisplayHeight: number;
    let offsetX: number;
    let offsetY: number;

    if (imgAspect > containerAspect) {
      // Image is wider - fits to width
      actualDisplayWidth = imgRect.width;
      actualDisplayHeight = imgRect.width / imgAspect;
      offsetX = 0;
      offsetY = (imgRect.height - actualDisplayHeight) / 2;
    } else {
      // Image is taller - fits to height
      actualDisplayHeight = imgRect.height;
      actualDisplayWidth = imgRect.height * imgAspect;
      offsetX = (imgRect.width - actualDisplayWidth) / 2;
      offsetY = 0;
    }

    // Calculate scale factors from displayed size to natural size
    const scaleX = w / actualDisplayWidth;
    const scaleY = h / actualDisplayHeight;

    const exportCanvas = document.createElement('canvas');
    exportCanvas.width = w;
    exportCanvas.height = h;

    const ctx = exportCanvas.getContext('2d')!;

    // Draw the ad image at full resolution
    ctx.drawImage(adImg, 0, 0, w, h);

    // Create a temporary canvas to extract only the relevant portion of heatmap
    const tempCanvas = document.createElement('canvas');
    tempCanvas.width = w;
    tempCanvas.height = h;
    const tempCtx = tempCanvas.getContext('2d')!;

    // Draw only the portion of heatmap that corresponds to the actual image
    tempCtx.scale(scaleX, scaleY);
    tempCtx.drawImage(
      hmCanvas,
      imgRect.left + offsetX,
      imgRect.top + offsetY,
      actualDisplayWidth,
      actualDisplayHeight,
      0,
      0,
      actualDisplayWidth,
      actualDisplayHeight
    );

    // Composite the cropped heatmap onto the export canvas
    ctx.drawImage(tempCanvas, 0, 0);

    // Use JPEG instead of PNG for much smaller file size (~5-10x smaller)
    const url = exportCanvas.toDataURL('image/jpeg', 0.8);
    // ---------------------------------------

    // 2. Send data to backend to process (including heatmap image)
    if (this.currentSessionId) {
      console.log(`📤 Sending ${this.collectedGazePoints.length} points and heatmap image to backend...`);
      this.sessionService.processSession(this.currentSessionId, this.collectedGazePoints, url).subscribe({
        next: (metrics) => {
          console.log('✅ Session processed successfully. Metrics:', metrics);
        },
        error: (err) => console.error('❌ Failed to process session:', err)
      });
    }

    if (typeof webgazer !== 'undefined') {
      webgazer.pause();
    }

    this.showMessage = true;
  }

  cancel(): void {
    console.log('🛑 Cancel clicked, stopping WebGazer and returning to main.');
    clearTimeout(this.timerRef);

    // Stop WebGazer
    if (typeof webgazer !== 'undefined') {
      try {
        webgazer.end();
      } catch (err) {
        console.error('⚠️ Error stopping WebGazer:', err);
      }
    }

    // Navigate to main page
    this.router.navigate(['/main']);
  }
}