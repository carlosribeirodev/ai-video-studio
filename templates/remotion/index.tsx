import React from 'react';
import {AbsoluteFill, Composition, interpolate, registerRoot, useCurrentFrame} from 'remotion';

function Abertura() {
  const opacity = interpolate(useCurrentFrame(), [0, 12], [0, 1], {extrapolateRight: 'clamp'});

  return (
    <AbsoluteFill style={{
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: '#101927',
      color: '#f1f5f9',
      font: '64px Arial, sans-serif',
    }}>
      <h1 style={{opacity}}>Abertura</h1>
    </AbsoluteFill>
  );
}

function Root() {
  return <Composition id="Abertura" component={Abertura} durationInFrames={60}
    fps={30} width={1280} height={720} />;
}

registerRoot(Root);
