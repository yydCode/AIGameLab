// assets/charts.js
// Interest Curve & Flow Channel Chart for Echo Town GDD
(function() {
  var style = getComputedStyle(document.documentElement);
  var accent = style.getPropertyValue('--accent').trim();
  var accentDark = style.getPropertyValue('--accent-dark').trim();
  var accent2 = style.getPropertyValue('--accent2').trim();
  var accent2Dark = style.getPropertyValue('--accent2-dark').trim();
  var accent3 = style.getPropertyValue('--accent3').trim();
  var accent4 = style.getPropertyValue('--accent4').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();
  var bg2 = style.getPropertyValue('--bg2').trim();
  var warn = style.getPropertyValue('--warn').trim();

  // --- Chart: Interest Curve & Flow Channel ---
  var chartEl = document.getElementById('chart-interest');
  if (!chartEl) return;

  var chart = echarts.init(chartEl, null, { renderer: 'svg' });

  // X-axis: game progression stages
  var stages = ['序章', '第一章\n初次共鸣', '日常\n探索期', '第二章\n遗迹发现', '第三章\n危机事件', '日常\n重建期', '第四章\n小镇复兴', '第五章\n世界之歌', '结局\n沙盒模式'];

  // Interest/engagement level (0-100)
  var interestCurve = [15, 35, 30, 45, 40, 55, 50, 75, 85, 70, 90, 95, 80];

  // Player skill level (lower bound of flow channel)
  var skillLevel = [5, 20, 25, 30, 35, 40, 45, 50, 60, 65, 75, 85, 80];

  // Challenge level (upper bound of flow channel)
  var challengeLevel = [20, 40, 35, 50, 55, 60, 55, 65, 75, 80, 85, 90, 85];

  // High points (peak moments)
  var peakPoints = [
    { coord: [1, 35], name: '第一次和声涌现' },
    { coord: [4, 45], name: '遗迹谜题' },
    { coord: [7, 75], name: '危机事件' },
    { coord: [11, 95], name: '世界之歌' }
  ];

  chart.setOption({
    backgroundColor: 'transparent',
    animation: false,
    grid: {
      top: 40,
      bottom: 60,
      left: 60,
      right: 30
    },
    legend: {
      data: ['兴趣曲线', '玩家能力', '挑战难度'],
      top: 5,
      textStyle: { color: ink, fontSize: 12 },
      itemWidth: 20,
      itemHeight: 12
    },
    tooltip: {
      trigger: 'axis',
      appendToBody: true,
      formatter: function(params) {
        var html = '<div style="font-size:13px;">';
        params.forEach(function(p) {
          html += '<span style="color:' + p.color + ';">●</span> ' + p.seriesName + ': ' + p.value + '<br/>';
        });
        html += '</div>';
        return html;
      }
    },
    xAxis: {
      type: 'category',
      data: stages,
      boundaryGap: false,
      axisLine: { lineStyle: { color: rule } },
      axisLabel: {
        color: muted,
        fontSize: 10,
        interval: 0,
        rotate: 0
      },
      splitLine: { show: false }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      name: '强度',
      nameTextStyle: { color: muted, fontSize: 12 },
      axisLine: { lineStyle: { color: rule } },
      axisLabel: { color: muted, fontSize: 11 },
      splitLine: { lineStyle: { color: rule, type: 'dashed' } }
    },
    series: [
      {
        name: '玩家能力',
        type: 'line',
        data: skillLevel,
        smooth: true,
        lineStyle: { color: accent3, width: 2, type: 'dashed' },
        itemStyle: { color: accent3 },
        symbol: 'none',
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(107, 159, 212, 0.08)' },
              { offset: 1, color: 'rgba(107, 159, 212, 0)' }
            ]
          }
        }
      },
      {
        name: '挑战难度',
        type: 'line',
        data: challengeLevel,
        smooth: true,
        lineStyle: { color: accent2, width: 2, type: 'dashed' },
        itemStyle: { color: accent2 },
        symbol: 'none',
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(232, 155, 108, 0.06)' },
              { offset: 1, color: 'rgba(232, 155, 108, 0)' }
            ]
          }
        }
      },
      {
        name: '兴趣曲线',
        type: 'line',
        data: interestCurve,
        smooth: true,
        lineStyle: { color: accent, width: 3 },
        itemStyle: { color: accent },
        symbol: 'circle',
        symbolSize: 8,
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(123, 174, 127, 0.2)' },
              { offset: 1, color: 'rgba(123, 174, 127, 0)' }
            ]
          }
        },
        markPoint: {
          symbol: 'pin',
          symbolSize: 40,
          data: peakPoints.map(function(p) {
            return {
              coord: p.coord,
              name: p.name,
              value: '',
              itemStyle: { color: warn },
              label: {
                show: true,
                formatter: p.name,
                fontSize: 9,
                color: ink,
                offset: [0, -5]
              }
            };
          })
        }
      }
    ]
  });

  window.addEventListener('resize', function() { chart.resize(); });
})();
