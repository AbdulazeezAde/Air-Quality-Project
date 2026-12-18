import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Defs, Line, LinearGradient, Path, Stop, Text as SvgText } from 'react-native-svg';

import { Brand } from '@/constants/theme';

type Point = { date: string; value: number };

const WIDTH = 320;
const HEIGHT = 220;
const PAD_LEFT = 34;
const PAD_RIGHT = 12;
const PAD_TOP = 16;
const PAD_BOTTOM = 26;

function catmullRomPath(points: { x: number; y: number }[]) {
  if (points.length < 3) {
    return points.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
  }
  let d = `M${points[0].x.toFixed(1)},${points[0].y.toFixed(1)}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i - 1] ?? points[i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2] ?? p2;
    const cp1x = p1.x + (p2.x - p0.x) / 6;
    const cp1y = p1.y + (p2.y - p0.y) / 6;
    const cp2x = p2.x - (p3.x - p1.x) / 6;
    const cp2y = p2.y - (p3.y - p1.y) / 6;
    d += ` C${cp1x.toFixed(1)},${cp1y.toFixed(1)} ${cp2x.toFixed(1)},${cp2y.toFixed(1)} ${p2.x.toFixed(1)},${p2.y.toFixed(1)}`;
  }
  return d;
}

export function LineChart({ data, height = HEIGHT }: { data: Point[]; height?: number }) {
  if (!data.length) {
    return (
      <View style={[styles.empty, { height }]}>
        <Text style={styles.emptyText}>No data yet — run a few predictions to see the trend.</Text>
      </View>
    );
  }

  const values = data.map((d) => d.value);
  const max = Math.max(...values);
  const min = Math.min(...values);
  const range = max - min || 1;
  const chartMax = max + range * 0.15;
  const chartMin = Math.max(0, min - range * 0.15);
  const chartRange = chartMax - chartMin || 1;

  const innerWidth = WIDTH - PAD_LEFT - PAD_RIGHT;
  const innerHeight = height - PAD_TOP - PAD_BOTTOM;

  const points = data.map((d, i) => {
    const x = PAD_LEFT + (data.length === 1 ? innerWidth / 2 : (i / (data.length - 1)) * innerWidth);
    const y = PAD_TOP + innerHeight - ((d.value - chartMin) / chartRange) * innerHeight;
    return { x, y };
  });

  const linePath = catmullRomPath(points);
  const areaPath = `${linePath} L${points[points.length - 1].x.toFixed(1)},${(PAD_TOP + innerHeight).toFixed(1)} L${points[0].x.toFixed(1)},${(PAD_TOP + innerHeight).toFixed(1)} Z`;

  const gridLines = [0, 0.25, 0.5, 0.75, 1];
  const labelStep = Math.max(1, Math.floor(data.length / 4));
  const latest = data[data.length - 1];

  return (
    <View>
      <View style={styles.headerRow}>
        <Text style={styles.latestLabel}>Latest AQI</Text>
        <Text style={styles.latestValue}>{latest.value}</Text>
      </View>
      <Svg width="100%" height={height} viewBox={`0 0 ${WIDTH} ${height}`}>
        <Defs>
          <LinearGradient id="aqiFill" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor={Brand.primary} stopOpacity={0.28} />
            <Stop offset="1" stopColor={Brand.primary} stopOpacity={0.02} />
          </LinearGradient>
        </Defs>

        {gridLines.map((g, i) => {
          const y = PAD_TOP + innerHeight * g;
          const value = Math.round(chartMax - g * chartRange);
          return (
            <React.Fragment key={i}>
              <Line x1={PAD_LEFT} y1={y} x2={WIDTH - PAD_RIGHT} y2={y} stroke={Brand.border} strokeWidth={1} />
              <SvgText x={PAD_LEFT - 8} y={y + 3} fontSize={9} fill={Brand.mutedLight} textAnchor="end">
                {value}
              </SvgText>
            </React.Fragment>
          );
        })}

        <Path d={areaPath} fill="url(#aqiFill)" stroke="none" />
        <Path d={linePath} stroke={Brand.primary} strokeWidth={2.5} fill="none" strokeLinecap="round" />

        {points.map((p, i) =>
          i % labelStep === 0 || i === points.length - 1 ? (
            <Circle key={i} cx={p.x} cy={p.y} r={3.5} fill={Brand.primary} stroke="#fff" strokeWidth={1.5} />
          ) : null
        )}

        {data.map((d, i) =>
          i % labelStep === 0 || i === data.length - 1 ? (
            <SvgText
              key={i}
              x={points[i].x}
              y={height - 6}
              fontSize={9}
              fill={Brand.mutedLight}
              textAnchor={i === 0 ? 'start' : i === data.length - 1 ? 'end' : 'middle'}>
              {d.date.slice(5)}
            </SvgText>
          ) : null
        )}
      </Svg>
    </View>
  );
}

const styles = StyleSheet.create({
  empty: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 12,
  },
  emptyText: {
    color: Brand.mutedLight,
    textAlign: 'center',
  },
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'baseline',
    marginBottom: 6,
  },
  latestLabel: {
    color: Brand.mutedLight,
    fontSize: 12,
  },
  latestValue: {
    color: Brand.text,
    fontSize: 18,
    fontWeight: '800',
  },
});
