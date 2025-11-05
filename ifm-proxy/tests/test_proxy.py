"""
Unit tests for the IFM Proxy Service.
"""
import pytest
import asyncio
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import json

from src.proxy.server import TransactionProxy
from src.utils.config import Config, ServiceConfig, ProxyConfig, TargetConfig, DatabaseConfig, StorageConfig


@pytest.fixture
def mock_config():
    """Create a mock configuration for testing"""
    service = ServiceConfig(
        name="test-proxy",
        port=5687,
        log_level="INFO"
    )
    
    proxy = ProxyConfig(
        max_queue_size=100,
        batch_size=10,
        batch_timeout_seconds=0.1,
        capture_enabled=True
    )
    
    target = TargetConfig(
        endpoint="http://localhost:2345/test",
        timeout=5
    )
    
    database = DatabaseConfig(
        monitor_enabled=False,
        connections=[]
    )
    
    storage = StorageConfig(
        data_dir="test_data",
        format="json"
    )
    
    from src.utils.config import HealthCheckConfig, MonitoringConfig, SecurityConfig, DevelopmentConfig
    
    config = Config(
        service=service,
        proxy=proxy,
        target=target,
        database=database,
        storage=storage,
        healthcheck=HealthCheckConfig(),
        monitoring=MonitoringConfig(),
        security=SecurityConfig(),
        development=DevelopmentConfig()
    )
    
    return config


@pytest.mark.asyncio
async def test_proxy_initialization(mock_config):
    """Test proxy initialization"""
    proxy = TransactionProxy(mock_config, {})
    assert proxy is not None
    assert proxy.running is False
    assert len(proxy.captured_transactions) == 0


@pytest.mark.asyncio
async def test_proxy_start_stop(mock_config):
    """Test proxy start and stop"""
    proxy = TransactionProxy(mock_config, {})
    
    await proxy.start()
    assert proxy.running is True
    assert proxy.client_session is not None
    
    await proxy.stop()
    assert proxy.running is False


@pytest.mark.asyncio
async def test_statistics(mock_config):
    """Test statistics collection"""
    proxy = TransactionProxy(mock_config, {})
    
    stats = proxy.get_statistics()
    assert 'total_received' in stats
    assert 'total_forwarded' in stats
    assert 'uptime_seconds' in stats
    assert stats['total_received'] == 0


@pytest.mark.asyncio
async def test_xml_parsing(mock_config):
    """Test XML parsing functionality"""
    proxy = TransactionProxy(mock_config, {})
    
    xml_string = '<root><item>test</item></root>'
    result = proxy._parse_xml_simple(xml_string)
    
    assert result is not None
    assert 'item' in result


def test_prepare_headers(mock_config):
    """Test header preparation for forwarding"""
    proxy = TransactionProxy(mock_config, {})
    
    original_headers = {
        'content-type': 'application/json',
        'authorization': 'Bearer token',
        'user-agent': 'test-client',
        'x-custom': 'value'
    }
    
    forward_headers = proxy._prepare_forward_headers(original_headers, 'application/json')
    
    assert 'content-type' in forward_headers
    assert 'authorization' in forward_headers
    assert 'x-proxied-by' in forward_headers
    assert forward_headers['x-proxied-by'] == 'IFM-Proxy'


@pytest.mark.asyncio
async def test_latency_stats_update(mock_config):
    """Test latency statistics update"""
    proxy = TransactionProxy(mock_config, {})
    
    # First update
    proxy.stats['total_forwarded'] = 1
    proxy._update_latency_stats(10.0)
    assert proxy.stats['avg_latency_ms'] == 10.0
    
    # Second update
    proxy.stats['total_forwarded'] = 2
    proxy._update_latency_stats(20.0)
    assert proxy.stats['avg_latency_ms'] == 15.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
