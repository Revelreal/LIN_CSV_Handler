// 数据处理页面JavaScript代码

// 查看处理结果
async function viewProcessResult(fileId) {
    const resultDiv = document.getElementById('process-result');
    resultDiv.innerHTML = '<p>加载中...</p>';

    try {
        const response = await fetch(`/process-data/${fileId}`, {
            method: 'POST'
        });

        if (!response.ok) {
            throw new Error('请求失败');
        }

        const result = await response.json();

        if (result.status === 'success') {
            displayResult(result);
        } else {
            resultDiv.innerHTML = `<p class="status-error">处理失败: ${result.message}</p>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<p class="status-error">加载失败: ${error.message}</p>`;
    }
}

// 显示处理结果
function displayResult(result) {
    const resultDiv = document.getElementById('process-result');

    let dataQualitySection = '';
    if (result.data_quality) {
        dataQualitySection = `
        <div class="result-section">
            <h3>数据质量</h3>
            <pre>
${JSON.stringify(result.data_quality, null, 2)}
            </pre>
        </div>
        `;
    }

    const html = `
        <div class="result-section">
            <h3>基本信息</h3>
            <pre>
${JSON.stringify(result.basic_info, null, 2)}
            </pre>
        </div>

        ${dataQualitySection}

        <div class="result-section">
            <h3>LIN协议处理</h3>
            <pre>
${JSON.stringify(result.lin_processing, null, 2)}
            </pre>
        </div>

        <div class="result-section">
            <h3>处理统计</h3>
            <div style="background: rgba(255, 255, 255, 0.8); padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);">
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px;">
                    <div style="text-align: center; padding: 15px; background: #f0f9ff; border-radius: 8px; border: 1px solid #bfdbfe;">
                        <div style="font-size: 2rem; margin-bottom: 10px;">📊</div>
                        <h4 style="margin: 0 0 5px 0; color: #1e40af;">处理周期</h4>
                        <p style="margin: 0; font-size: 1.5rem; font-weight: 600; color: #3b82f6;">${result.lin_processing.processed_cycles || 0}</p>
                    </div>
                    <div style="text-align: center; padding: 15px; background: #f0fdf4; border-radius: 8px; border: 1px solid #bbf7d0;">
                        <div style="font-size: 2rem; margin-bottom: 10px;">🖥️</div>
                        <h4 style="margin: 0 0 5px 0; color: #166534;">设备数据</h4>
                        <p style="margin: 0; font-size: 1.5rem; font-weight: 600; color: #22c55e;">${result.lin_processing.processed_devices || 0}</p>
                    </div>
                    <div style="text-align: center; padding: 15px; background: #fefce8; border-radius: 8px; border: 1px solid #fde68a;">
                        <div style="font-size: 2rem; margin-bottom: 10px;">⚡</div>
                        <h4 style="margin: 0 0 5px 0; color: #78350f;">处理状态</h4>
                        <p style="margin: 0; font-size: 1.5rem; font-weight: 600; color: #eab308;">${result.lin_processing.processing_status || '未知'}</p>
                    </div>
                    <div style="text-align: center; padding: 15px; background: #fdf2f8; border-radius: 8px; border: 1px solid #fbcfe8;">
                        <div style="font-size: 2rem; margin-bottom: 10px;">⏰</div>
                        <h4 style="margin: 0 0 5px 0; color: #9d174d;">处理时间</h4>
                        <p style="margin: 0; font-size: 1.5rem; font-weight: 600; color: #ec4899;">${new Date(result.lin_processing.processed_at || new Date()).toLocaleString()}</p>
                    </div>
                </div>
            </div>
        </div>
    `;

    resultDiv.innerHTML = html;
}

// 设备数据可视化
let deviceChart = null;
let currentDeviceData = null;

// 加载设备数据
async function loadDeviceData() {
    const deviceSelect = document.getElementById('device-select');
    const deviceId = deviceSelect.value;
    const loadingDiv = document.getElementById('chart-loading');

    loadingDiv.style.display = 'flex';
    loadingDiv.innerHTML = `
        <div style="text-align: center;">
            <div style="font-size: 2rem; margin-bottom: 10px;">🔄</div>
            <p>正在加载设备 ${deviceId} 数据...</p>
        </div>
    `;

    try {
        const response = await fetch(`/get-device-data/${deviceId}`);
        
        if (!response.ok) {
            throw new Error('请求失败');
        }

        const result = await response.json();

        if (result.status === 'success') {
            currentDeviceData = result.data;
            drawChart();
        } else {
            throw new Error(result.message || '加载失败');
        }
    } catch (error) {
        loadingDiv.innerHTML = `
            <div style="text-align: center; color: #ef4444;">
                <div style="font-size: 2rem; margin-bottom: 10px;">❌</div>
                <p>加载失败: ${error.message}</p>
            </div>
        `;
    }
}

// 绘制图表
function drawChart() {
    const dataTypeSelect = document.getElementById('data-type-select');
    const dataType = dataTypeSelect.value;
    const loadingDiv = document.getElementById('chart-loading');
    const ctx = document.getElementById('device-chart').getContext('2d');

    if (!currentDeviceData || currentDeviceData.length === 0) {
        loadingDiv.innerHTML = `
            <div style="text-align: center;">
                <div style="font-size: 2rem; margin-bottom: 10px;">📊</div>
                <p>暂无设备数据</p>
            </div>
        `;
        return;
    }

    // 准备数据
    const labels = currentDeviceData.map(item => item.index);
    const values = currentDeviceData.map(item => item[dataType]);

    // 获取数据类型名称
    const dataTypeName = dataTypeSelect.options[dataTypeSelect.selectedIndex].text;

    // 销毁旧图表
    if (deviceChart) {
        deviceChart.destroy();
    }

    // 创建新图表
    deviceChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: dataTypeName,
                data: values,
                borderColor: getColorForDataType(dataType),
                backgroundColor: getColorForDataType(dataType, 0.1),
                borderWidth: 2,
                tension: 0.3,
                pointRadius: 3,
                pointHoverRadius: 5,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: `设备 ${document.getElementById('device-select').value} - ${dataTypeName} 数据趋势`,
                    font: {
                        size: 16,
                        weight: 'bold'
                    },
                    padding: {
                        top: 10,
                        bottom: 20
                    }
                },
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    mode: 'index',
                    intersect: false,
                    callbacks: {
                        label: function(context) {
                            const item = currentDeviceData[context.dataIndex];
                            return `${dataTypeName}: ${context.raw}\n时间戳: ${item.timestamp}\n周期: ${item.cycle_id}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '数据点序号'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: '数值'
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                }
            }
        }
    });

    loadingDiv.style.display = 'none';
}

// 获取数据类型对应的颜色
function getColorForDataType(dataType, alpha = 1) {
    const colorMap = {
        'green_1': `rgba(34, 197, 94, ${alpha})`,
        'green_2': `rgba(16, 185, 129, ${alpha})`,
        'green_3': `rgba(5, 150, 105, ${alpha})`,
        'yellow_1': `rgba(234, 179, 8, ${alpha})`,
        'yellow_2': `rgba(202, 138, 4, ${alpha})`,
        'yellow_3': `rgba(161, 98, 7, ${alpha})`,
        'red_1': `rgba(239, 68, 68, ${alpha})`,
        'red_2': `rgba(220, 38, 38, ${alpha})`,
        'red_3': `rgba(185, 28, 28, ${alpha})`
    };
    return colorMap[dataType] || `rgba(59, 130, 246, ${alpha})`;
}

// 一键删除设备数据
async function deleteDeviceData() {
    if (!confirm('确定要删除所有设备的进制转换数据吗？此操作不可恢复！')) {
        return;
    }

    const loadingDiv = document.getElementById('chart-loading');
    loadingDiv.style.display = 'flex';
    loadingDiv.innerHTML = `
        <div style="text-align: center;">
            <div style="font-size: 2rem; margin-bottom: 10px;">🗑️</div>
            <h3>正在删除设备数据...</h3>
            <p style="color: #6b7280; margin-top: 10px;">删除所有device表和周期表</p>
            <div style="margin-top: 30px; width: 100%; height: 8px; background: #e5e7eb; border-radius: 4px; overflow: hidden;">
                <div id="delete-progress" style="height: 100%; background: linear-gradient(90deg, #ef4444, #f87171); width: 0%; transition: width 0.3s ease;"></div>
            </div>
        </div>
    `;

    // 模拟进度
    let progress = 0;
    const progressInterval = setInterval(() => {
        progress += 10;
        if (progress <= 90) {
            document.getElementById('delete-progress').style.width = `${progress}%`;
        }
    }, 200);

    try {
        const response = await fetch('/delete-device-data', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        clearInterval(progressInterval);
        document.getElementById('delete-progress').style.width = '100%';

        if (!response.ok) {
            throw new Error('删除失败');
        }

        const result = await response.json();

        if (result.status === 'success') {
            setTimeout(() => {
                loadingDiv.innerHTML = `
                    <div style="text-align: center; color: #10b981;">
                        <div style="font-size: 2rem; margin-bottom: 10px;">✅</div>
                        <h3>删除成功！</h3>
                        <p>成功删除 ${result.deleted_tables} 个设备表</p>
                        <button onclick="location.reload()" class="btn" style="margin-top: 20px;">刷新页面</button>
                    </div>
                `;
            }, 1000);
        } else {
            throw new Error(result.message || '删除失败');
        }
    } catch (error) {
        clearInterval(progressInterval);
        loadingDiv.innerHTML = `
            <div style="text-align: center; color: #ef4444;">
                <div style="font-size: 2rem; margin-bottom: 10px;">❌</div>
                <h3>删除失败</h3>
                <p>${error.message}</p>
            </div>
        `;
    }
}

// 改进的解析进度显示
function startParsing(fileId) {
    const resultDiv = document.getElementById('process-result');
    resultDiv.innerHTML = `
        <div style="text-align: center; padding: 40px;">
            <div style="font-size: 3rem; margin-bottom: 20px;">🔄</div>
            <h3>正在解析数据...</h3>
            <p style="color: #6b7280; margin-top: 10px;">执行LIN协议数据解析和进制转换</p>
            <div class="process-progress">
                <div id="parsing-progress" class="process-progress-bar"></div>
            </div>
            <p id="parsing-status" class="process-status">准备开始...</p>
            <p id="cycle-count" class="cycle-count">当前处理周期: 0</p>
        </div>
    `;

    // 可爱的加载文本和emoji
    const loadingMessages = [
        '🚀 正在发射数据处理火箭...',
        '🔍 正在仔细检查每一个数据帧...',
        '⚙️ 齿轮转动中，数据转换进行时...',
        '🌈 正在为数据穿上彩色的衣服...',
        '🧠 大脑高速运转中，解析LIN协议...',
        '💾 正在为数据找个温暖的家...',
        '⚡ 电力十足，进制转换快如闪电...',
        '📊 正在绘制漂亮的数据图表...',
        '🎯 精准定位每一个通信周期...',
        '✨ 给数据加点魔法，让它更闪亮...'
    ];

    let messageIndex = 0;
    const statusInterval = setInterval(() => {
        messageIndex = (messageIndex + 1) % loadingMessages.length;
        document.getElementById('parsing-status').textContent = loadingMessages[messageIndex];
    }, 2000);

    // 使用EventSource接收服务器发送的事件
    const eventSource = new EventSource(`/process-data/${fileId}?stream=true`);
    
    let estimatedTotalCycles = 1;
    
    eventSource.onmessage = function(event) {
        try {
            const data = JSON.parse(event.data);
            
            if (data.status === 'processing') {
                // 更新当前周期数
                const currentCycle = data.current_cycle || 0;
                estimatedTotalCycles = data.estimated_total_cycles || estimatedTotalCycles;
                
                // 更新进度条
                const progress = Math.min(100, Math.round((currentCycle / estimatedTotalCycles) * 100));
                document.getElementById('parsing-progress').style.width = `${progress}%`;
                
                // 更新周期数显示
                document.getElementById('cycle-count').textContent = `当前处理周期: ${currentCycle}`;
                
                // 如果有消息，更新状态
                if (data.message) {
                    document.getElementById('parsing-status').textContent = data.message;
                }
            } else if (data.status === 'success') {
                // 处理完成，显示结果
                clearInterval(statusInterval);
                eventSource.close();
                
                // 更新进度条为100%
                document.getElementById('parsing-progress').style.width = '100%';
                document.getElementById('parsing-status').textContent = '🎉 解析完成！';
                document.getElementById('cycle-count').textContent = `共处理周期: ${data.lin_processing.processed_cycles}`;
                
                setTimeout(() => {
                    displayResult(data);
                }, 1000);
            } else if (data.status === 'error') {
                // 处理错误
                clearInterval(statusInterval);
                eventSource.close();
                resultDiv.innerHTML = `<p class="status-error">处理失败: ${data.message}</p>`;
            }
        } catch (error) {
            console.error('解析服务器消息失败:', error);
        }
    };
    
    eventSource.onerror = function(error) {
        clearInterval(statusInterval);
        eventSource.close();
        console.error('EventSource错误:', error);
        // 尝试使用传统的fetch方法
        fallbackParsing(fileId);
    };
}

// 备用解析方法（当SSE不可用时）
async function fallbackParsing(fileId) {
    try {
        const response = await fetch(`/process-data/${fileId}`, {
            method: 'POST'
        });

        if (!response.ok) {
            throw new Error('请求失败');
        }

        const result = await response.json();

        if (result.status === 'success') {
            displayResult(result);
        } else {
            const resultDiv = document.getElementById('process-result');
            resultDiv.innerHTML = `<p class="status-error">处理失败: ${result.message}</p>`;
        }
    } catch (error) {
        const resultDiv = document.getElementById('process-result');
        resultDiv.innerHTML = `<p class="status-error">解析失败: ${error.message}</p>`;
    }
}

// 下载CSV格式数据
function downloadCSV() {
    const deviceSelect = document.getElementById('device-select');
    const deviceId = deviceSelect.value;
    const loadingDiv = document.getElementById('chart-loading');

    loadingDiv.style.display = 'flex';
    loadingDiv.innerHTML = `
        <div style="text-align: center;">
            <div style="font-size: 2rem; margin-bottom: 10px;">📥</div>
            <p>正在准备CSV文件...</p>
        </div>
    `;

    // 触发下载
    window.location.href = `/download-csv/${deviceId}`;

    // 2秒后隐藏加载提示
    setTimeout(() => {
        loadingDiv.style.display = 'none';
    }, 2000);
}

// 下载Excel格式数据
function downloadExcel() {
    const deviceSelect = document.getElementById('device-select');
    const deviceId = deviceSelect.value;
    const loadingDiv = document.getElementById('chart-loading');

    loadingDiv.style.display = 'flex';
    loadingDiv.innerHTML = `
        <div style="text-align: center;">
            <div style="font-size: 2rem; margin-bottom: 10px;">📊</div>
            <p>正在准备Excel文件...</p>
        </div>
    `;

    // 触发下载
    window.location.href = `/download-excel/${deviceId}`;

    // 2秒后隐藏加载提示
    setTimeout(() => {
        loadingDiv.style.display = 'none';
    }, 2000);
}

// 页面加载完成后初始化
window.addEventListener('DOMContentLoaded', function() {
    // 监听数据类型变化
    document.getElementById('data-type-select').addEventListener('change', function() {
        if (currentDeviceData) {
            drawChart();
        }
    });
});
