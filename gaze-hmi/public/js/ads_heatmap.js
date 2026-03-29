// js/ads_heatmap.js
console.log('ads_heatmap.js is initialized, runAdsHeatmap:', runAdsHeatmap);
//  Ad images
const ads = [
    'ads/ad.jpeg',
    'ads/du.jpeg',
    'ads/honda.jpeg',
    'ads/mcDonalds.jpeg',
    'ads/nosporlas.jpeg'
];

/**
 * Combines ad + heatmap and download it
 */
function exportHeatmap(adName) {
    const adImg = document.getElementById('ad-image');
    const hmCanvas = document.querySelector('#heatmapContainer canvas');
    const w = adImg.clientWidth, h = adImg.clientHeight;
    const exportCanvas = document.createElement('canvas');
    exportCanvas.width = w; exportCanvas.height = h;
    const ctx = exportCanvas.getContext('2d');
    ctx.drawImage(adImg, 0, 0, w, h);
    ctx.drawImage(hmCanvas, 0, 0, w, h);
    const url = exportCanvas.toDataURL('image/png');
    const a = document.createElement('a');
    a.href = url;
    a.download = adName.replace(/\W+/g,'_') + '_heatmap.png';
    a.click();
}

/**
 * Look at ads one by one, heatmap, save
 */
async function runAdsHeatmap() {
    const adWrapper = document.getElementById('ad-wrapper');
    const adImg     = document.getElementById('ad-image');
    const hmCont    = document.getElementById('heatmapContainer');

    for (let adPath of ads) {
        // Reset
        hmCont.innerHTML = '';
        // Show ad
        adImg.src = adPath;
        adWrapper.style.display = 'block';
        // New heatmap instance
        heatmapInstance = h337.create({
        container: hmCont,
        radius: 30,
        maxOpacity: 0.6,
        minOpacity: 0,
        blur: 0.85
        });
        // Gather information for 10 seconds
        await new Promise(r => setTimeout(r, 10000));
        // Download image with heatmap layer
        exportHeatmap(adPath.split('/').pop());
    }

    adWrapper.style.display = 'none';
}

window.runAdsHeatmap = runAdsHeatmap;
