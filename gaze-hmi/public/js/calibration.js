// "use strict";

var PointCalibrate = 0;
var CalibrationPoints = {};
var isCalibrated = false;

/**
 * Clear the canvas and the calibration button.
 */
function ClearCanvas() {
  document.querySelectorAll('.Calibration').forEach(function (i) {
    i.style.setProperty('display', 'none');
  });
  var canvas = document.getElementById("plotting_canvas");
  if (canvas) {
    canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height);
  }
}

/**
 * Show the instruction of using calibration at the start up screen.
 */
function PopUpInstruction() {
  ClearCanvas();
  swal({
    title: "Calibration",
    text: "Please click on each of the 9 points on the screen. You must click on each point 5 times till it goes yellow. This will calibrate your eye movements.",
    buttons: {
      cancel: false,
      confirm: true
    }
  }).then(function (isConfirm) {
    ShowCalibrationPoint();
  });
}

/**
 * Show the help instructions right at the start.
 */
function helpModalShow() {
  var modal = document.getElementById('helpModal');
  if (modal && typeof bootstrap !== 'undefined') {
    new bootstrap.Modal(modal).show();
  }
}

/**
 * Calculate accuracy after calibration
 */
function calcAccuracy() {
  swal({
    title: "Calculating measurement",
    text: "Please don't move your mouse & stare at the middle dot for the next 5 seconds. This will allow us to calculate the accuracy of our predictions.",
    closeOnEsc: false,
    allowOutsideClick: false,
    closeModal: true
  }).then(function () {
    store_points_variable(); // start storing the prediction points

    sleep(5000).then(function () {
      stop_storing_points_variable(); // stop storing the prediction points
      var past50 = webgazer.getStoredPoints(); // retrieve the stored points

      var precision = 0;
      try {
        if (past50 && past50[0] && past50[0].length > 0) {
          precision = calculatePrecision(past50);
        }
      } catch (err) {
        console.error('Precision calculation error:', err);
      }

      console.log('📏 Calibration precision:', precision + '%');

      var precisionTitle = "Your accuracy measure is " + precision + "%";
      var precisionText = "";
      var showConfirm = true;

      if (precision < 40) {
        precisionText = "Accuracy is low. Please recalibrate. Tips: Good lighting, sit closer to camera, look at each point while clicking.";
        showConfirm = false;
      } else if (precision < 60) {
        precisionText = "Moderate accuracy. You can proceed or recalibrate for better results.";
      } else {
        precisionText = "Good accuracy! Calibration is successful.";
      }

      var swalConfig = {
        title: precisionTitle,
        text: precisionText,
        allowOutsideClick: false,
        buttons: showConfirm ? {
          cancel: "Recalibrate",
          confirm: "Continue (" + precision + "%)"
        } : {
          cancel: false,
          confirm: "Recalibrate"
        }
      };

      swal(swalConfig).then(function (isConfirm) {
        if (isConfirm && showConfirm) {
          ClearCanvas();

          // Save calibration flag
          window.sessionStorage.setItem('calibrated', 'true');

          try {
            webgazer.end();
            console.log('✅ WebGazer model saved.');
          } catch (err) {
            console.error('❌ WebGazer save error:', err);
          }

          // Dispatch event to Angular component
          window.dispatchEvent(new CustomEvent('calibrationComplete'));

          setTimeout(function () {
            window.location.href = '/';
          }, 100);
        } else {
          // Recalibrate
          webgazer.clearData();
          ClearCalibration();
          ClearCanvas();
          ShowCalibrationPoint();
        }
      });
    });
  });
}

/**
 * Handle calibration point click
 */
function calPointClick(node) {
  var id = node.id;

  if (!CalibrationPoints[id]) {
    CalibrationPoints[id] = 0;
  }
  CalibrationPoints[id]++;

  if (CalibrationPoints[id] == 5) {
    node.style.setProperty('background-color', 'yellow');
    node.setAttribute('disabled', 'disabled');
    PointCalibrate++;
  } else if (CalibrationPoints[id] < 5) {
    var opacity = 0.2 * CalibrationPoints[id] + 0.2;
    node.style.setProperty('opacity', opacity);
  }

  // Show the middle calibration point after all other points have been clicked
  if (PointCalibrate == 8) {
    document.getElementById('Pt5').style.removeProperty('display');
  }

  if (PointCalibrate >= 9) {
    // Hide all calibration points except middle
    document.querySelectorAll('.Calibration').forEach(function (i) {
      i.style.setProperty('display', 'none');
    });
    document.getElementById('Pt5').style.removeProperty('display');

    // Clear canvas
    var canvas = document.getElementById("plotting_canvas");
    if (canvas) {
      canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height);
    }

    // Calculate accuracy
    calcAccuracy();
  }
}

/**
 * Initialize calibration on page load
 */
function docLoad() {
  ClearCanvas();
  helpModalShow();

  document.querySelectorAll('.Calibration').forEach(function (i) {
    i.addEventListener('click', function () {
      calPointClick(i);
    });
  });
}
window.addEventListener('load', docLoad);

/**
 * Show the Calibration Points
 */
function ShowCalibrationPoint() {
  document.querySelectorAll('.Calibration').forEach(function (i) {
    i.style.removeProperty('display');
  });
  document.getElementById('Pt5').style.setProperty('display', 'none');
}

/**
 * Clear calibration buttons memory
 */
function ClearCalibration() {
  document.querySelectorAll('.Calibration').forEach(function (i) {
    i.style.setProperty('background-color', 'red');
    i.style.setProperty('opacity', '0.2');
    i.removeAttribute('disabled');
  });

  CalibrationPoints = {};
  PointCalibrate = 0;
}

function sleep(time) {
  return new Promise(function (resolve) { setTimeout(resolve, time); });
}
