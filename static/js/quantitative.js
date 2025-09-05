/**
 * 量化信息页面JavaScript功能
 */

// 全局变量
let currencyData = [];
let indicatorData = [];
let tradingData = [];
let orderData = [];
let takeProfitData = [];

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
    console.log('量化信息页面已加载');
    // 可以在这里添加初始化逻辑
});

// ==================== 获取交易币种功能 ====================

/**
 * 获取交易币种数据
 */
async function getTradingCurrencies() {
    showLoading('正在获取交易币种数据...');
    
    try {
        const response = await fetch('/api/quantitative/currencies', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            currencyData = result.data;
            updateLastUpdateTime('currencyLastUpdate', result.timestamp);
            displayCurrencyData(currencyData);
            showAlert('success', '交易币种数据获取成功！');
        } else {
            showAlert('error', result.message || '获取交易币种数据失败');
        }
    } catch (error) {
        hideLoading();
        console.error('获取交易币种数据失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 显示币种数据
 */
function displayCurrencyData(data) {
    const content = document.getElementById('dataContent');
    
    if (!data || data.length === 0) {
        content.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-coins"></i>
                <p>暂无币种数据</p>
            </div>
        `;
        return;
    }
    
    const tableHtml = `
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>排名</th>
                        <th>币种</th>
                        <th>榜单类型</th>
                        <th>交易量</th>
                        <th>持仓量</th>
                        <th>波动量</th>
                        <th>更新时间</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.map((item, index) => `
                        <tr class="fade-in">
                            <td>
                                <span class="rank-badge ${index < 3 ? 'top-3' : index >= data.length - 3 ? 'bottom-3' : 'middle'}">
                                    ${index + 1}
                                </span>
                            </td>
                            <td><strong>${item.symbol}</strong></td>
                            <td>
                                <span class="badge bg-primary">${getVolumeTypeText(item.volume_type)}</span>
                            </td>
                            <td class="number-positive">${formatNumber(item.volume_24h)}</td>
                            <td class="number-neutral">${formatNumber(item.open_interest)}</td>
                            <td class="number-negative">${formatNumber(item.volatility)}%</td>
                            <td class="text-muted small">${formatBeijingTime(item.timestamp)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
    
    content.innerHTML = tableHtml;
}

/**
 * 获取榜单类型文本
 */
function getVolumeTypeText(volumeType) {
    const types = {
        '1': '持仓量',
        '2': '波动量', 
        '3': '交易量',
        '12': '持仓+波动',
        '13': '持仓+交易',
        '23': '波动+交易',
        '123': '全部榜单'
    };
    return types[volumeType] || '未知';
}

/**
 * 查看币种数据
 */
function viewCurrencyData() {
    if (currencyData.length === 0) {
        showAlert('warning', '请先获取币种数据');
        return;
    }
    
    const modal = new bootstrap.Modal(document.getElementById('dataViewModal'));
    document.getElementById('dataViewTitle').innerHTML = '<i class="fas fa-coins me-2"></i>交易币种数据';
    
    const content = `
        <div class="row mb-3">
            <div class="col-md-3">
                <div class="stats-card">
                    <div class="stats-number">${currencyData.length}</div>
                    <div class="stats-label">总币种数</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card">
                    <div class="stats-number">${currencyData.filter(item => item.volume_type.includes('1')).length}</div>
                    <div class="stats-label">持仓量榜单</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card">
                    <div class="stats-number">${currencyData.filter(item => item.volume_type.includes('2')).length}</div>
                    <div class="stats-label">波动量榜单</div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="stats-card">
                    <div class="stats-number">${currencyData.filter(item => item.volume_type.includes('3')).length}</div>
                    <div class="stats-label">交易量榜单</div>
                </div>
            </div>
        </div>
        ${displayCurrencyData(currencyData)}
    `;
    
    document.getElementById('dataViewContent').innerHTML = content;
    modal.show();
}

// ==================== 获取币种指标数据功能 ====================

/**
 * 获取币种指标数据
 */
async function getCurrencyIndicators() {
    showLoading('正在获取币种指标数据...');
    
    try {
        const response = await fetch('/api/quantitative/indicators', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            indicatorData = result.data;
            updateLastUpdateTime('indicatorLastUpdate', result.timestamp);
            displayIndicatorData(indicatorData);
            showAlert('success', '币种指标数据获取成功！');
        } else {
            showAlert('error', result.message || '获取币种指标数据失败');
        }
    } catch (error) {
        hideLoading();
        console.error('获取币种指标数据失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 显示指标数据
 */
function displayIndicatorData(data) {
    const content = document.getElementById('dataContent');
    
    if (!data || data.length === 0) {
        content.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-chart-bar"></i>
                <p>暂无指标数据</p>
            </div>
        `;
        return;
    }
    
    const tableHtml = `
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>币种</th>
                        <th>当前价格</th>
                        <th>24h涨跌</th>
                        <th>RSI</th>
                        <th>MACD</th>
                        <th>布林带</th>
                        <th>成交量</th>
                        <th>更新时间</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.map(item => `
                        <tr class="fade-in">
                            <td><strong>${item.symbol}</strong></td>
                            <td class="number-neutral">$${formatNumber(item.current_price)}</td>
                            <td class="${item.change_24h >= 0 ? 'number-positive' : 'number-negative'}">
                                ${item.change_24h >= 0 ? '+' : ''}${item.change_24h.toFixed(2)}%
                            </td>
                            <td class="number-neutral">${item.rsi ? item.rsi.toFixed(2) : '-'}</td>
                            <td class="number-neutral">${item.macd ? item.macd.toFixed(4) : '-'}</td>
                            <td class="number-neutral">${item.bollinger ? item.bollinger.toFixed(2) : '-'}</td>
                            <td class="number-positive">${formatNumber(item.volume_24h)}</td>
                            <td class="text-muted small">${formatBeijingTime(item.timestamp)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
    
    content.innerHTML = tableHtml;
}

/**
 * 查看指标数据
 */
function viewIndicatorData() {
    if (indicatorData.length === 0) {
        showAlert('warning', '请先获取指标数据');
        return;
    }
    
    const modal = new bootstrap.Modal(document.getElementById('dataViewModal'));
    document.getElementById('dataViewTitle').innerHTML = '<i class="fas fa-chart-bar me-2"></i>币种指标数据';
    
    const content = `
        <div class="row mb-3">
            <div class="col-md-4">
                <div class="stats-card">
                    <div class="stats-number">${indicatorData.length}</div>
                    <div class="stats-label">监控币种数</div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="stats-card">
                    <div class="stats-number">${indicatorData.filter(item => item.change_24h > 0).length}</div>
                    <div class="stats-label">上涨币种</div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="stats-card">
                    <div class="stats-number">${indicatorData.filter(item => item.change_24h < 0).length}</div>
                    <div class="stats-label">下跌币种</div>
                </div>
            </div>
        </div>
        ${displayIndicatorData(indicatorData)}
    `;
    
    document.getElementById('dataViewContent').innerHTML = content;
    modal.show();
}

// ==================== 新增可交易数据功能 ====================

/**
 * 打开添加交易币种模态框
 */
function openAddTradingModal() {
    const modal = new bootstrap.Modal(document.getElementById('addTradingModal'));
    modal.show();
}

/**
 * 添加交易币种
 */
async function addTradingCurrency() {
    const symbol = document.getElementById('tradingSymbol').value.trim();
    const type = document.getElementById('tradingType').value;
    const strategy = document.getElementById('tradingStrategy').value;
    const amount = document.getElementById('tradingAmount').value;
    
    if (!symbol || !type || !strategy || !amount) {
        showAlert('warning', '请填写所有必填字段');
        return;
    }
    
    showLoading('正在添加交易币种...');
    
    try {
        const response = await fetch('/api/quantitative/trading', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                symbol: symbol,
                type: type,
                strategy: strategy,
                amount: parseFloat(amount)
            })
        });
        
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            showAlert('success', '交易币种添加成功！');
            bootstrap.Modal.getInstance(document.getElementById('addTradingModal')).hide();
            document.getElementById('addTradingForm').reset();
            updateLastUpdateTime('tradingLastUpdate', result.timestamp);
        } else {
            showAlert('error', result.message || '添加交易币种失败');
        }
    } catch (error) {
        hideLoading();
        console.error('添加交易币种失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 查看交易列表
 */
async function viewTradingList() {
    showLoading('正在加载交易列表...');
    
    try {
        const response = await fetch('/api/quantitative/trading');
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            tradingData = result.data;
            displayTradingData(tradingData);
        } else {
            showAlert('error', result.message || '获取交易列表失败');
        }
    } catch (error) {
        hideLoading();
        console.error('获取交易列表失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 显示交易数据
 */
function displayTradingData(data) {
    const content = document.getElementById('dataContent');
    
    if (!data || data.length === 0) {
        content.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-list"></i>
                <p>暂无交易数据</p>
            </div>
        `;
        return;
    }
    
    const tableHtml = `
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>币种</th>
                        <th>交易类型</th>
                        <th>交易策略</th>
                        <th>交易金额</th>
                        <th>状态</th>
                        <th>创建时间</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.map(item => `
                        <tr class="fade-in">
                            <td><strong>${item.symbol}</strong></td>
                            <td><span class="badge bg-info">${getTradingTypeText(item.type)}</span></td>
                            <td><span class="badge bg-warning">${getStrategyText(item.strategy)}</span></td>
                            <td class="number-positive">${item.amount} USDT</td>
                            <td>
                                <span class="status-badge ${item.is_active ? 'status-active' : 'status-inactive'}">
                                    ${item.is_active ? '活跃' : '暂停'}
                                </span>
                            </td>
                            <td class="text-muted small">${formatBeijingTime(item.created_at)}</td>
                            <td>
                                <button class="btn btn-sm btn-outline-primary me-1" onclick="editTradingItem(${item.id})">
                                    <i class="fas fa-edit"></i>
                                </button>
                                <button class="btn btn-sm btn-outline-danger" onclick="deleteTradingItem(${item.id})">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
    
    content.innerHTML = tableHtml;
}

/**
 * 获取交易类型文本
 */
function getTradingTypeText(type) {
    const types = {
        'volume': '交易量',
        'open_interest': '持仓量',
        'volatility': '波动量',
        'all': '全部'
    };
    return types[type] || type;
}

/**
 * 获取策略文本
 */
function getStrategyText(strategy) {
    const strategies = {
        'grid': '网格策略',
        'dca': '定投策略',
        'momentum': '动量策略',
        'mean_reversion': '均值回归'
    };
    return strategies[strategy] || strategy;
}

// ==================== 可交易数据下单功能 ====================

/**
 * 执行交易订单
 */
async function executeTradingOrders() {
    if (tradingData.length === 0) {
        showAlert('warning', '请先添加交易币种');
        return;
    }
    
    if (!confirm('确定要执行所有交易订单吗？')) {
        return;
    }
    
    showLoading('正在执行交易订单...');
    
    try {
        const response = await fetch('/api/quantitative/orders', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            orderData = result.data;
            updateLastUpdateTime('orderLastUpdate', result.timestamp);
            displayOrderData(orderData);
            showAlert('success', '交易订单执行成功！');
        } else {
            showAlert('error', result.message || '执行交易订单失败');
        }
    } catch (error) {
        hideLoading();
        console.error('执行交易订单失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 查看订单历史
 */
async function viewOrderHistory() {
    showLoading('正在加载订单历史...');
    
    try {
        const response = await fetch('/api/quantitative/orders');
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            orderData = result.data;
            displayOrderData(orderData);
        } else {
            showAlert('error', result.message || '获取订单历史失败');
        }
    } catch (error) {
        hideLoading();
        console.error('获取订单历史失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 显示订单数据
 */
function displayOrderData(data) {
    const content = document.getElementById('dataContent');
    
    if (!data || data.length === 0) {
        content.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-exchange-alt"></i>
                <p>暂无订单数据</p>
            </div>
        `;
        return;
    }
    
    const tableHtml = `
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>订单ID</th>
                        <th>币种</th>
                        <th>订单类型</th>
                        <th>数量</th>
                        <th>价格</th>
                        <th>状态</th>
                        <th>创建时间</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.map(item => `
                        <tr class="fade-in">
                            <td class="text-muted small">${item.order_id}</td>
                            <td><strong>${item.symbol}</strong></td>
                            <td><span class="badge ${item.side === 'buy' ? 'bg-success' : 'bg-danger'}">${item.side === 'buy' ? '买入' : '卖出'}</span></td>
                            <td class="number-neutral">${formatNumber(item.size)}</td>
                            <td class="number-neutral">$${formatNumber(item.price)}</td>
                            <td>
                                <span class="status-badge ${getOrderStatusClass(item.status)}">
                                    ${getOrderStatusText(item.status)}
                                </span>
                            </td>
                            <td class="text-muted small">${formatBeijingTime(item.created_at)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
    
    content.innerHTML = tableHtml;
}

/**
 * 获取订单状态样式类
 */
function getOrderStatusClass(status) {
    const classes = {
        'filled': 'status-active',
        'pending': 'status-pending',
        'cancelled': 'status-inactive',
        'failed': 'status-inactive'
    };
    return classes[status] || 'status-neutral';
}

/**
 * 获取订单状态文本
 */
function getOrderStatusText(status) {
    const texts = {
        'filled': '已成交',
        'pending': '待成交',
        'cancelled': '已取消',
        'failed': '失败'
    };
    return texts[status] || status;
}

// ==================== 仓位止盈下单功能 ====================

/**
 * 执行止盈操作
 */
async function executeTakeProfit() {
    showLoading('正在执行止盈操作...');
    
    try {
        const response = await fetch('/api/quantitative/take-profit', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            takeProfitData = result.data;
            updateLastUpdateTime('takeProfitLastUpdate', result.timestamp);
            displayTakeProfitData(takeProfitData);
            showAlert('success', '止盈操作执行成功！');
        } else {
            showAlert('error', result.message || '执行止盈操作失败');
        }
    } catch (error) {
        hideLoading();
        console.error('执行止盈操作失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 查看止盈历史
 */
async function viewTakeProfitHistory() {
    showLoading('正在加载止盈历史...');
    
    try {
        const response = await fetch('/api/quantitative/take-profit');
        const result = await response.json();
        hideLoading();
        
        if (result.success) {
            takeProfitData = result.data;
            displayTakeProfitData(takeProfitData);
        } else {
            showAlert('error', result.message || '获取止盈历史失败');
        }
    } catch (error) {
        hideLoading();
        console.error('获取止盈历史失败:', error);
        showAlert('error', '网络错误，请稍后重试');
    }
}

/**
 * 显示止盈数据
 */
function displayTakeProfitData(data) {
    const content = document.getElementById('dataContent');
    
    if (!data || data.length === 0) {
        content.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-target"></i>
                <p>暂无止盈数据</p>
            </div>
        `;
        return;
    }
    
    const tableHtml = `
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>币种</th>
                        <th>持仓数量</th>
                        <th>平均价格</th>
                        <th>当前价格</th>
                        <th>止盈价格</th>
                        <th>收益率</th>
                        <th>状态</th>
                        <th>执行时间</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.map(item => `
                        <tr class="fade-in">
                            <td><strong>${item.symbol}</strong></td>
                            <td class="number-neutral">${formatNumber(item.position_size)}</td>
                            <td class="number-neutral">$${formatNumber(item.avg_price)}</td>
                            <td class="number-neutral">$${formatNumber(item.current_price)}</td>
                            <td class="number-positive">$${formatNumber(item.take_profit_price)}</td>
                            <td class="${item.roi >= 0 ? 'number-positive' : 'number-negative'}">
                                ${item.roi >= 0 ? '+' : ''}${item.roi.toFixed(2)}%
                            </td>
                            <td>
                                <span class="status-badge ${getOrderStatusClass(item.status)}">
                                    ${getOrderStatusText(item.status)}
                                </span>
                            </td>
                            <td class="text-muted small">${formatBeijingTime(item.created_at)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
    
    content.innerHTML = tableHtml;
}

// ==================== 通用功能 ====================

/**
 * 刷新所有数据
 */
async function refreshAllData() {
    showLoading('正在刷新所有数据...');
    
    try {
        // 并行获取所有数据
        const promises = [
            fetch('/api/quantitative/currencies').then(r => r.json()),
            fetch('/api/quantitative/indicators').then(r => r.json()),
            fetch('/api/quantitative/trading').then(r => r.json()),
            fetch('/api/quantitative/orders').then(r => r.json()),
            fetch('/api/quantitative/take-profit').then(r => r.json())
        ];
        
        const results = await Promise.all(promises);
        hideLoading();
        
        // 更新数据
        if (results[0].success) {
            currencyData = results[0].data;
            updateLastUpdateTime('currencyLastUpdate', results[0].timestamp);
        }
        
        if (results[1].success) {
            indicatorData = results[1].data;
            updateLastUpdateTime('indicatorLastUpdate', results[1].timestamp);
        }
        
        if (results[2].success) {
            tradingData = results[2].data;
            updateLastUpdateTime('tradingLastUpdate', results[2].timestamp);
        }
        
        if (results[3].success) {
            orderData = results[3].data;
            updateLastUpdateTime('orderLastUpdate', results[3].timestamp);
        }
        
        if (results[4].success) {
            takeProfitData = results[4].data;
            updateLastUpdateTime('takeProfitLastUpdate', results[4].timestamp);
        }
        
        showAlert('success', '所有数据刷新成功！');
    } catch (error) {
        hideLoading();
        console.error('刷新数据失败:', error);
        showAlert('error', '刷新数据失败，请稍后重试');
    }
}

/**
 * 更新最后更新时间
 */
function updateLastUpdateTime(elementId, timestamp) {
    const element = document.getElementById(elementId);
    if (element && timestamp) {
        const updateTime = formatBeijingTime(timestamp);
        element.textContent = `最后更新: ${updateTime}`;
    }
}

/**
 * 显示加载状态
 */
function showLoading(text = '正在处理，请稍候...') {
    document.getElementById('loadingText').textContent = text;
    const modal = new bootstrap.Modal(document.getElementById('loadingModal'));
    modal.show();
}

/**
 * 隐藏加载状态
 */
function hideLoading() {
    const modal = bootstrap.Modal.getInstance(document.getElementById('loadingModal'));
    if (modal) {
        modal.hide();
    }
}

/**
 * 显示提示信息
 */
function showAlert(type, message) {
    const alertClass = {
        'success': 'alert-success',
        'error': 'alert-danger',
        'warning': 'alert-warning',
        'info': 'alert-info'
    }[type] || 'alert-info';
    
    const alertHtml = `
        <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : type === 'warning' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    // 在页面顶部显示提示
    const container = document.querySelector('.container-fluid');
    const alertDiv = document.createElement('div');
    alertDiv.innerHTML = alertHtml;
    container.insertBefore(alertDiv.firstElementChild, container.firstElementChild);
    
    // 3秒后自动消失
    setTimeout(() => {
        const alert = container.querySelector('.alert');
        if (alert) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }
    }, 3000);
}

/**
 * 格式化数字
 */
function formatNumber(num) {
    if (num === null || num === undefined) return '-';
    if (num >= 1000000) {
        return (num / 1000000).toFixed(2) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(2) + 'K';
    } else {
        return num.toFixed(2);
    }
}

/**
 * 导出数据
 */
function exportData() {
    // 这里可以实现数据导出功能
    showAlert('info', '数据导出功能开发中...');
}
