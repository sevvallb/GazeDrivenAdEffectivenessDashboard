import { Component, AfterViewInit } from '@angular/core';

declare var webgazer: any;
declare var h337: any;
declare var PopUpInstruction: any;

@Component({
  selector: 'app-gaze-dashboard',
  templateUrl: './gaze-dashboard.html',
  styleUrls: ['./gaze-dashboard.css']
})
export class GazeDashboardComponent implements AfterViewInit {

  heatmapInstance: any;

  ngAfterViewInit(): void {
    // WebGazer başlat
    webgazer.setRegression('ridge')
      .showVideoPreview(true)
      .showPredictionPoints(true)
      .showFaceOverlay(true)
      .showFaceFeedbackBox(true)
      .begin()
      .then(() => {
        PopUpInstruction();
      });

    // Calibration sonrası heatmap başlat
    (window as any).swal = (opts: any) => {
      return (window as any).origSwal(opts).then((res: any) => {
        if ((window as any).isCalibrated) this.startHeatmap();
        return res;
      });
    };
  }

  startHeatmap() {
    const container = document.getElementById('heatmapContainer');
    if (!container) return;

    this.heatmapInstance = h337.create({
      container: container,
      radius: 30,
      maxOpacity: .6,
      minOpacity: 0,
      blur: .85
    });

    webgazer.setGazeListener((data: any) => {
      if (data) this.heatmapInstance.addData({ x: data.x, y: data.y, value: 1 });
    });
  }
}
