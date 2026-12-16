const {openBrowser} = require('@remotion/renderer');

async function probeGpu(gl) {
  const browser = await openBrowser('chrome', {
    chromiumOptions: {gl},
    logLevel: 'error',
  });
  try {
    // Headless Shell may not serve chrome://gpu. Query the same browser via CDP.
    const {value} = await browser.connection.send('SystemInfo.getInfo');
    const status = value.gpu.featureStatus?.webgl;
    const renderer = value.gpu.auxAttributes?.glRenderer;
    const hardware = status === 'enabled' && Boolean(renderer) &&
      !/swiftshader|llvmpipe|softpipe|software|basic render|lavapipe/i.test(renderer);

    console.log(JSON.stringify({status, renderer, hardware}));
    process.exitCode = hardware ? 0 : 1;
  } finally {
    await browser.close({silent: true});
  }
}

probeGpu(process.argv[2]).catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
