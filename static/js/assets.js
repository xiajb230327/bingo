// 全局变量
let assetsData = null;

// 时间处理函数
function formatBeijingTime(isoString) {
    if (!isoString) return '';
    
    try {
        const date = new Date(isoString);
        // 转换为北京时间 (UTC+8)
        const beijingTime = new Date(date.getTime() + (8 * 60 * 60 * 1000));
        return beijingTime.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        });
    } catch (error) {
        console.error('时间格式化错误:', error);
        return isoString;
    }
}

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    loadAssetsData();
});

// 加载资产数据
async function loadAssetsData() {
    try {
        // 调用真实的API端点
        const response = await fetch('/api/assets-data');
        const result = await response.json();
        
        if (result.success) {
            assetsData = result.data;
            displayAssetsData(result.data);
            
            // 显示数据来源和时间戳
            if (result.source === 'OKX API') {
                console.log('✅ 使用真实OKX API数据');
                showDataSourceInfo('OKX API', result.timestamp, result.note);
            } else {
                console.log('⚠️ 使用模拟数据');
                showDataSourceInfo('模拟数据', result.timestamp, result.note);
            }
        } else {
            // API调用失败，显示错误信息
            console.error('API错误:', result.error);
            Swal.fire('警告', result.message || '获取资产数据失败', 'warning');
            
            // 使用模拟数据作为备用
            const mockData = generateMockAssetsData();
            assetsData = mockData;
            displayAssetsData(mockData);
            showDataSourceInfo('模拟数据 (备用)', new Date().toISOString(), 'API调用失败，使用备用数据');
        }
    } catch (error) {
        console.error('网络错误:', error);
        Swal.fire('错误', '网络错误，请重试', 'error');
        
        // 使用模拟数据作为备用
        const mockData = generateMockAssetsData();
        assetsData = mockData;
        displayAssetsData(mockData);
        showDataSourceInfo('模拟数据 (备用)', new Date().toISOString(), '网络错误，使用备用数据');
    }
}

// 显示数据来源信息
function showDataSourceInfo(source, timestamp, note) {
    const infoElement = document.getElementById('dataSourceInfo');
    if (infoElement) {
        const time = formatBeijingTime(timestamp);
        infoElement.innerHTML = `
            <div class="alert alert-info alert-dismissible fade show" role="alert">
                <i class="fas fa-info-circle me-2"></i>
                <strong>数据来源:</strong> ${source} | 
                <strong>更新时间:</strong> ${time}
                ${note ? `<br><small class="text-muted">${note}</small>` : ''}
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
    }
}

// 生成模拟资产数据（备用方案）
function generateMockAssetsData() {
    return {
        totalBalance: 106.55,
        totalEquity: 103.02,
        floatingPnL: -3.53,
        availableBalance: 0.00,
        maintenanceMarginRate: 610.72,
        currentLeverage: 10.03,
        riskLevel: '低风险',
        assets: [
            {
                currency: 'USDT',
                equity: 103.0152,
                floatingPnL: -3.5271,
                balance: 106.5423,
                occupied: 103.2920,
                available: 0.0000
            }
        ]
    };
}

// 显示资产数据
function displayAssetsData(data) {
    // 更新总资产概览
    document.getElementById('totalBalance').textContent = formatCurrency(data.totalBalance);
    document.getElementById('totalEquity').textContent = formatCurrency(data.totalEquity);
    document.getElementById('floatingPnL').textContent = formatCurrency(data.floatingPnL, true);
    document.getElementById('availableBalance').textContent = formatCurrency(data.availableBalance);
    
    // 更新保证金信息
    document.getElementById('maintenanceMarginRate').textContent = data.maintenanceMarginRate.toFixed(2) + '%';
    document.getElementById('currentLeverage').textContent = data.currentLeverage.toFixed(2) + 'x';
    document.getElementById('riskLevel').textContent = data.riskLevel;
    
    // 更新币种资产详情表格
    updateAssetsTable(data.assets);
}

// 更新资产表格
function updateAssetsTable(assets) {
    const tbody = document.getElementById('assetsTableBody');
    tbody.innerHTML = '';
    
    if (!assets || assets.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted">暂无资产数据</td></tr>';
        return;
    }
    
    assets.forEach(asset => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>
                <div class="d-flex align-items-center">
                    <span class="badge bg-primary me-2">${asset.currency}</span>
                    ${asset.currency}
                </div>
            </td>
            <td>
                <div>${asset.equity.toFixed(4)}</div>
                <small class="text-muted">${formatCurrency(asset.equity)}</small>
            </td>
            <td class="${asset.floatingPnL >= 0 ? 'text-success' : 'text-danger'}">
                <div>${asset.floatingPnL.toFixed(4)}</div>
                <small class="text-muted">${formatCurrency(asset.floatingPnL, true)}</small>
            </td>
            <td>
                <div>${asset.balance.toFixed(4)}</div>
                <small class="text-muted">${formatCurrency(asset.balance)}</small>
            </td>
            <td>
                <div>${asset.occupied.toFixed(4)}</div>
                <small class="text-muted">${formatCurrency(asset.occupied)}</small>
            </td>
            <td>
                <div>${asset.available.toFixed(4)}</div>
                <small class="text-muted">${formatCurrency(asset.available)}</small>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// 格式化货币显示
function formatCurrency(amount, showSign = false) {
    if (amount === 0) return '$0.00';
    
    const sign = showSign && amount > 0 ? '+' : '';
    return sign + '$' + Math.abs(amount).toLocaleString('en-US', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

// 刷新资产数据
async function refreshAssets() {
    const button = event.target;
    const originalText = button.innerHTML;
    
    // 显示加载状态
    button.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>刷新中...';
    button.disabled = true;
    
    try {
        // 重新加载真实数据
        await loadAssetsData();
        
        Swal.fire({
            icon: 'success',
            title: '刷新成功',
            text: '资产数据已更新',
            timer: 1500,
            showConfirmButton: false
        });
    } catch (error) {
        Swal.fire('错误', '刷新资产数据失败', 'error');
    } finally {
        // 恢复按钮状态
        button.innerHTML = originalText;
        button.disabled = false;
    }
}

// 导出资产报告
function exportAssets() {
    if (!assetsData) return;
    
    const report = {
        exportTime: new Date().toISOString(),
        totalBalance: assetsData.totalBalance,
        totalEquity: assetsData.totalEquity,
        floatingPnL: assetsData.floatingPnL,
        availableBalance: assetsData.availableBalance,
        maintenanceMarginRate: assetsData.maintenanceMarginRate,
        currentLeverage: assetsData.currentLeverage,
        riskLevel: assetsData.riskLevel,
        assets: assetsData.assets
    };
    
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `assets_report_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    Swal.fire({
        icon: 'success',
        title: '导出成功',
        text: '资产报告已下载到本地',
        timer: 2000,
        showConfirmButton: false
    });
}

// 显示资产历史
function showAssetHistory() {
    // 生成模拟历史数据
    const historyData = generateMockHistoryData();
    updateHistoryTable(historyData);
    
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('assetHistoryModal'));
    modal.show();
}

// 显示划转模态框
function showTransferModal() {
    // 显示模态框
    const modal = new bootstrap.Modal(document.getElementById('transferModal'));
    modal.show();
}

// 执行划转
function executeTransfer() {
    const fromAccount = document.getElementById('transferFrom').value;
    const toAccount = document.getElementById('transferTo').value;
    const currency = document.getElementById('transferCurrency').value;
    const amount = parseFloat(document.getElementById('transferAmount').value);
    
    if (!fromAccount || !toAccount || !amount) {
        Swal.fire('错误', '请填写完整的划转信息', 'error');
        return;
    }
    
    if (fromAccount === toAccount) {
        Swal.fire('错误', '不能划转到同一账户', 'error');
        return;
    }
    
    // 模拟划转操作
    Swal.fire({
        title: '划转确认',
        text: `确认从${fromAccount}账户划转${amount} ${currency}到${toAccount}账户？`,
        icon: 'question',
        showCancelButton: true,
        confirmButtonText: '确认',
        cancelButtonText: '取消'
    }).then((result) => {
        if (result.isConfirmed) {
            // 模拟划转延迟
            Swal.fire({
                title: '划转中',
                text: '正在处理划转请求...',
                allowOutsideClick: false,
                didOpen: () => {
                    Swal.showLoading();
                }
            });
            
            setTimeout(() => {
                Swal.fire({
                    icon: 'success',
                    title: '划转成功',
                    text: `已成功划转${amount} ${currency}`,
                    timer: 2000,
                    showConfirmButton: false
                });
                
                // 关闭模态框
                const modal = bootstrap.Modal.getInstance(document.getElementById('transferModal'));
                modal.hide();
                
                // 刷新资产数据
                loadAssetsData();
            }, 2000);
        }
    });
}

// 生成模拟历史数据
function generateMockHistoryData() {
    return [
        {
            time: '2024-09-03 15:13:00',
            currency: 'USDT',
            type: '开空',
            amount: '-103.29',
            balance: '106.54'
        },
        {
            time: '2024-09-03 15:10:00',
            currency: 'USDT',
            type: '充值',
            amount: '+100.00',
            balance: '209.84'
        },
        {
            time: '2024-09-03 15:05:00',
            currency: 'USDT',
            type: '开多',
            amount: '-50.00',
            balance: '109.84'
        }
    ];
}

// 更新历史表格
function updateHistoryTable(historyData) {
    const tbody = document.getElementById('assetHistoryTableBody');
    tbody.innerHTML = '';
    
    if (historyData.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">暂无历史记录</td></tr>';
        return;
    }
    
    historyData.forEach(record => {
        const row = document.createElement('tr');
        const typeClass = record.type === '开多' || record.type === '充值' ? 'text-success' : 'text-danger';
        
        row.innerHTML = `
            <td>${record.time}</td>
            <td><span class="badge bg-primary">${record.currency}</span></td>
            <td class="${typeClass}">${record.type}</td>
            <td class="${typeClass}">${record.amount}</td>
            <td>${record.balance}</td>
        `;
        tbody.appendChild(row);
    });
}
