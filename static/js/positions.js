/**
 * 仓位信息页面JavaScript功能
 */

// 全局变量
let positionsData = [];
let summaryData = {};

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

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    loadPositionsData();
    loadPositionsSummary();
    
    // 设置自动刷新（每5分钟）
    setInterval(function() {
        loadPositionsData();
        loadPositionsSummary();
    }, 5 * 60 * 1000);
});

/**
 * 加载仓位数据
 */
async function loadPositionsData() {
    try {
        showLoadingState();
        
        const response = await fetch('/api/positions');
        const result = await response.json();
        
        if (result.success) {
            positionsData = result.data || [];
            displayPositionsData(positionsData);
            updateLastUpdateTime(result.timestamp);
        } else {
            showError('加载仓位数据失败: ' + result.message);
        }
    } catch (error) {
        console.error('加载仓位数据错误:', error);
        showError('网络错误，请检查连接');
    } finally {
        hideLoadingState();
    }
}

/**
 * 加载仓位摘要
 */
async function loadPositionsSummary() {
    try {
        const response = await fetch('/api/positions/summary');
        const result = await response.json();
        
        if (result.success) {
            summaryData = result.data || {};
            displayPositionsSummary(summaryData);
        } else {
            console.error('加载仓位摘要失败:', result.message);
        }
    } catch (error) {
        console.error('加载仓位摘要错误:', error);
    }
}

/**
 * 显示仓位数据
 */
function displayPositionsData(positions) {
    const tbody = document.getElementById('positionsTableBody');
    
    if (!positions || positions.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="14" class="text-center text-muted">
                    <div class="empty-state">
                        <i class="fas fa-chart-line"></i>
                        <h5>暂无仓位数据</h5>
                        <p>点击"更新数据"按钮获取最新仓位信息</p>
                    </div>
                </td>
            </tr>
        `;
        return;
    }
    
    tbody.innerHTML = positions.map(position => {
        const roi = position.roi || 0;
        const roiClass = roi > 0 ? 'roi-positive' : roi < 0 ? 'roi-negative' : 'roi-neutral';
        const roiText = (roi * 100).toFixed(2) + '%';
        
        const sideClass = position.side === 'long' ? 'side-long' : 'side-short';
        const sideText = position.side === 'long' ? '多头' : '空头';
        
        const rankClass = position.roi_rank <= 3 ? 'top-3' : position.roi_rank >= positions.length - 2 ? 'bottom-3' : '';
        
        const pnlClass = position.unrealized_pnl > 0 ? 'number-positive' : 
                        position.unrealized_pnl < 0 ? 'number-negative' : 'number-neutral';
        
        const updateTime = formatBeijingTime(position.update_time);
        
        return `
            <tr class="fade-in">
                <td>
                    <span class="rank-badge ${rankClass}">${position.roi_rank}</span>
                </td>
                <td><strong>${position.symbol}</strong></td>
                <td><span class="${sideClass}">${sideText}</span></td>
                <td class="number-neutral">${formatNumber(position.position_usdt)} USDT</td>
                <td class="number-neutral">${formatNumber(position.position_10_1_usdt)} USDT</td>
                <td class="number-neutral">${formatNumber(position.avg_entry_price, 8)}</td>
                <td class="number-neutral">${formatNumber(position.current_price, 8)}</td>
                <td class="number-negative">${formatNumber(position.loss_1_price, 8)}</td>
                <td class="number-positive">${formatNumber(position.profit_1_price, 8)}</td>
                <td class="${pnlClass}">${formatNumber(position.unrealized_pnl)} USDT</td>
                <td class="number-neutral">${formatNumber(position.margin_used)} USDT</td>
                <td><span class="badge bg-secondary">${position.leverage}x</span></td>
                <td class="${roiClass}">${roiText}</td>
                <td class="text-muted small">${updateTime}</td>
            </tr>
        `;
    }).join('');
}

/**
 * 显示仓位摘要
 */
function displayPositionsSummary(summary) {
    document.getElementById('totalPositions').textContent = summary.total_positions || 0;
    
    const totalPnL = summary.total_pnl || 0;
    const pnlElement = document.getElementById('totalPnL');
    pnlElement.textContent = formatNumber(totalPnL) + ' USDT';
    pnlElement.className = 'mb-0 ' + (totalPnL > 0 ? 'number-positive' : totalPnL < 0 ? 'number-negative' : 'number-neutral');
    
    document.getElementById('totalValue').textContent = formatNumber(summary.total_position_value || 0) + ' USDT';
    
    const avgROI = summary.avg_roi || 0;
    const roiElement = document.getElementById('avgROI');
    roiElement.textContent = (avgROI * 100).toFixed(2) + '%';
    roiElement.className = 'mb-0 ' + (avgROI > 0 ? 'number-positive' : avgROI < 0 ? 'number-negative' : 'number-neutral');
}

/**
 * 更新仓位数据
 */
async function updatePositions() {
    try {
        // 显示加载模态框
        const loadingModal = new bootstrap.Modal(document.getElementById('loadingModal'));
        loadingModal.show();
        
        const response = await fetch('/api/positions/update', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        
        // 隐藏加载模态框
        loadingModal.hide();
        
        if (result.success) {
            showSuccess('仓位信息更新成功！');
            positionsData = result.data || [];
            summaryData = result.summary || {};
            displayPositionsData(positionsData);
            displayPositionsSummary(summaryData);
            updateLastUpdateTime(result.timestamp);
        } else {
            showError('更新失败: ' + result.message);
        }
    } catch (error) {
        console.error('更新仓位数据错误:', error);
        showError('网络错误，请检查连接');
        
        // 确保隐藏加载模态框
        const loadingModal = bootstrap.Modal.getInstance(document.getElementById('loadingModal'));
        if (loadingModal) {
            loadingModal.hide();
        }
    }
}

/**
 * 导出仓位数据
 */
function exportPositions() {
    if (!positionsData || positionsData.length === 0) {
        showWarning('暂无数据可导出');
        return;
    }
    
    try {
        // 准备导出数据
        const exportData = positionsData.map(pos => ({
            '排名': pos.roi_rank,
            '币种': pos.symbol,
            '方向': pos.side === 'long' ? '多头' : '空头',
            '持仓价值(USDT)': pos.position_usdt,
            '十分之一(USDT)': pos.position_10_1_usdt,
            '平均开仓价': pos.avg_entry_price,
            '当前价格': pos.current_price,
            '亏损1%价格': pos.loss_1_price,
            '盈利1%价格': pos.profit_1_price,
            '未实现盈亏(USDT)': pos.unrealized_pnl,
            '保证金(USDT)': pos.margin_used,
            '杠杆': pos.leverage + 'x',
            '收益率': (pos.roi * 100).toFixed(2) + '%',
            '更新时间': formatBeijingTime(pos.update_time)
        }));
        
        // 转换为CSV格式
        const csvContent = convertToCSV(exportData);
        
        // 下载文件
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const link = document.createElement('a');
        const url = URL.createObjectURL(blob);
        link.setAttribute('href', url);
        link.setAttribute('download', `仓位信息_${new Date().toISOString().slice(0, 10)}.csv`);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        
        showSuccess('数据导出成功！');
    } catch (error) {
        console.error('导出数据错误:', error);
        showError('导出失败，请重试');
    }
}

/**
 * 转换为CSV格式
 */
function convertToCSV(data) {
    if (!data || data.length === 0) return '';
    
    const headers = Object.keys(data[0]);
    const csvRows = [];
    
    // 添加标题行
    csvRows.push(headers.join(','));
    
    // 添加数据行
    data.forEach(row => {
        const values = headers.map(header => {
            const value = row[header];
            // 处理包含逗号的值
            return typeof value === 'string' && value.includes(',') ? `"${value}"` : value;
        });
        csvRows.push(values.join(','));
    });
    
    return csvRows.join('\n');
}

/**
 * 格式化数字
 */
function formatNumber(num, decimals = 2) {
    if (num === null || num === undefined || isNaN(num)) return '0.00';
    
    const formatted = parseFloat(num).toFixed(decimals);
    
    // 添加千分位分隔符
    if (decimals === 2) {
        return formatted.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    }
    
    return formatted;
}

/**
 * 更新最后更新时间
 */
function updateLastUpdateTime(timestamp) {
    const element = document.getElementById('lastUpdate');
    if (element && timestamp) {
        const updateTime = formatBeijingTime(timestamp);
        element.textContent = `最后更新: ${updateTime}`;
    }
}

/**
 * 显示加载状态
 */
function showLoadingState() {
    const tbody = document.getElementById('positionsTableBody');
    tbody.innerHTML = `
        <tr class="loading-row">
            <td colspan="14" class="text-center">
                <i class="fas fa-spinner fa-spin me-2"></i>加载中...
            </td>
        </tr>
    `;
}

/**
 * 隐藏加载状态
 */
function hideLoadingState() {
    // 加载状态会在displayPositionsData中被替换
}

/**
 * 显示成功消息
 */
function showSuccess(message) {
    Swal.fire({
        icon: 'success',
        title: '成功',
        text: message,
        timer: 2000,
        showConfirmButton: false
    });
}

/**
 * 显示错误消息
 */
function showError(message) {
    Swal.fire({
        icon: 'error',
        title: '错误',
        text: message,
        confirmButtonText: '确定'
    });
}

/**
 * 显示警告消息
 */
function showWarning(message) {
    Swal.fire({
        icon: 'warning',
        title: '警告',
        text: message,
        confirmButtonText: '确定'
    });
}
