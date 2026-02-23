import requests
from bs4 import BeautifulSoup
import random
import time
from concurrent.futures import ThreadPoolExecutor
import json
import re

class ProxyRotator:
    def __init__(self):
        self.proxies = []
        self.working_proxies = []
        self.current_index = 0
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0
        }
        self.authenticated_proxies = []  # For proxies with auth
        
    def add_authenticated_proxy(self, host, port, username, password):
        """Add a single authenticated proxy"""
        proxy = {
            'address': f"{host}:{port}",
            'username': username,
            'password': password,
            'formatted': f"{username}:{password}@{host}:{port}"
        }
        self.authenticated_proxies.append(proxy)
        self.working_proxies.append(proxy)
        return proxy
    
    def add_authenticated_proxies_bulk(self, proxy_list):
        """
        Add multiple authenticated proxies
        
        Format options:
        1. List of dicts: [{'host': '1.2.3.4', 'port': '8080', 'username': 'user', 'password': 'pass'}, ...]
        2. List of strings: ['user:pass@1.2.3.4:8080', 'user:pass@2.3.4.5:8080', ...]
        """
        for item in proxy_list:
            if isinstance(item, dict):
                self.add_authenticated_proxy(
                    item['host'],
                    item['port'],
                    item['username'],
                    item['password']
                )
            elif isinstance(item, str):
                # Parse format: user:pass@host:port
                match = re.match(r'(.+):(.+)@(.+):(\d+)', item)
                if match:
                    username, password, host, port = match.groups()
                    self.add_authenticated_proxy(host, port, username, password)
        
        return len(self.authenticated_proxies)
    
    def load_authenticated_proxies_from_file(self, filename='auth_proxies.json'):
        """
        Load authenticated proxies from JSON file
        
        File format:
        {
            "proxies": [
                {
                    "host": "proxy.example.com",
                    "port": "8080",
                    "username": "myuser",
                    "password": "mypass"
                }
            ]
        }
        """
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            count = self.add_authenticated_proxies_bulk(data.get('proxies', []))
            print(f"Loaded {count} authenticated proxies from {filename}")
            return True
        except FileNotFoundError:
            print(f"File {filename} not found")
            return False
        except Exception as e:
            print(f"Error loading authenticated proxies: {e}")
            return False
    
    def scrape_free_proxies(self, progress_callback=None):
        """Scrape free proxies (no authentication)"""
        all_proxies = []
        sources = [
            ('Free Proxy List', self._scrape_free_proxy_list),
            ('SSL Proxies', self._scrape_ssl_proxies),
            ('ProxyScrape API', self._scrape_proxyscrape_api),
            ('GeoNode', self._scrape_geonode)
        ]
        
        for i, (name, scraper_func) in enumerate(sources):
            if progress_callback:
                progress_callback(i, len(sources), name)
            
            proxies = scraper_func()
            all_proxies.extend(proxies)
            time.sleep(1)
        
        # Convert to standard format (dict with 'address' key for consistency)
        self.proxies = [{'address': p, 'username': None, 'password': None} for p in list(set(all_proxies))]
        return self.proxies
    
    def _scrape_free_proxy_list(self):
        proxies = []
        try:
            url = 'https://free-proxy-list.net/'
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            table = soup.find('table', {'class': 'table table-striped table-bordered'})
            if table:
                rows = table.find_all('tr')[1:]
                for row in rows[:100]:
                    cols = row.find_all('td')
                    if len(cols) >= 2:
                        ip = cols[0].text.strip()
                        port = cols[1].text.strip()
                        if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', ip):
                            proxies.append(f"{ip}:{port}")
        except:
            pass
        return proxies
    
    def _scrape_ssl_proxies(self):
        proxies = []
        try:
            url = 'https://www.sslproxies.org/'
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            table = soup.find('table', {'class': 'table table-striped table-bordered'})
            if table:
                rows = table.find_all('tr')[1:]
                for row in rows[:100]:
                    cols = row.find_all('td')
                    if len(cols) >= 2:
                        ip = cols[0].text.strip()
                        port = cols[1].text.strip()
                        if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', ip):
                            proxies.append(f"{ip}:{port}")
        except:
            pass
        return proxies
    
    def _scrape_proxyscrape_api(self):
        proxies = []
        try:
            url = 'https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all'
            response = requests.get(url, timeout=15)
            if response.status_code == 200:
                proxy_list = response.text.strip().split('\n')
                for proxy in proxy_list:
                    proxy = proxy.strip()
                    if ':' in proxy and len(proxy) < 30:
                        proxies.append(proxy)
        except:
            pass
        return proxies
    
    def _scrape_geonode(self):
        proxies = []
        try:
            url = 'https://proxylist.geonode.com/api/proxy-list?limit=500&page=1&sort_by=lastChecked&sort_type=desc'
            response = requests.get(url, timeout=15)
            if response.status_code == 200:
                data = response.json()
                for proxy in data.get('data', []):
                    ip = proxy.get('ip')
                    port = proxy.get('port')
                    if ip and port:
                        proxies.append(f"{ip}:{port}")
        except:
            pass
        return proxies
    
    def test_proxy(self, proxy_dict, timeout=8):
        """Test if a proxy is working (handles both auth and non-auth)"""
        try:
            # Build proxy URL with or without auth
            if proxy_dict.get('username') and proxy_dict.get('password'):
                proxy_url = f"http://{proxy_dict['username']}:{proxy_dict['password']}@{proxy_dict['address']}"
            else:
                proxy_url = f"http://{proxy_dict['address']}"
            
            proxies = {
                'http': proxy_url,
                'https': proxy_url
            }
            
            response = requests.get(
                'http://httpbin.org/ip',
                proxies=proxies,
                timeout=timeout,
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            
            if response.status_code == 200:
                return proxy_dict
        except:
            pass
        return None
    
    def validate_proxies(self, max_workers=30, progress_callback=None):
        """Test all proxies concurrently"""
        tested = 0
        total = len(self.proxies)
        
        self.working_proxies = []
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.test_proxy, proxy): proxy for proxy in self.proxies}
            
            for future in futures:
                tested += 1
                if progress_callback:
                    progress_callback(tested, total)
                
                result = future.result()
                if result:
                    self.working_proxies.append(result)
        
        return self.working_proxies
    
    def get_random_proxy(self):
        if not self.working_proxies:
            raise Exception("No working proxies available")
        return random.choice(self.working_proxies)
    
    def get_next_proxy(self):
        if not self.working_proxies:
            raise Exception("No working proxies available")
        proxy = self.working_proxies[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.working_proxies)
        return proxy
    
    def _format_proxy_for_request(self, proxy_dict):
        """Convert proxy dict to requests library format"""
        if proxy_dict.get('username') and proxy_dict.get('password'):
            proxy_url = f"http://{proxy_dict['username']}:{proxy_dict['password']}@{proxy_dict['address']}"
        else:
            proxy_url = f"http://{proxy_dict['address']}"
        
        return {
            'http': proxy_url,
            'https': proxy_url
        }
    
    def make_request(self, url, method='GET', rotation='random', max_retries=3, **kwargs):
        """Make a request using rotating proxies (supports authentication)"""
        self.stats['total_requests'] += 1
        
        for attempt in range(max_retries):
            try:
                proxy_dict = self.get_random_proxy() if rotation == 'random' else self.get_next_proxy()
                proxies = self._format_proxy_for_request(proxy_dict)
                
                if 'headers' not in kwargs:
                    kwargs['headers'] = {}
                if 'User-Agent' not in kwargs['headers']:
                    kwargs['headers']['User-Agent'] = 'Mozilla/5.0'
                if 'timeout' not in kwargs:
                    kwargs['timeout'] = 10
                
                if method.upper() == 'GET':
                    response = requests.get(url, proxies=proxies, **kwargs)
                else:
                    response = requests.post(url, proxies=proxies, **kwargs)
                
                self.stats['successful_requests'] += 1
                return response
                
            except Exception as e:
                if proxy_dict in self.working_proxies:
                    self.working_proxies.remove(proxy_dict)
                
                if attempt == max_retries - 1:
                    self.stats['failed_requests'] += 1
                    raise Exception(f"All retries failed: {str(e)[:50]}")
    
    def save_proxies(self, filename='working_proxies.json'):
        """Save working proxies to file"""
        with open(filename, 'w') as f:
            json.dump({
                'proxies': self.working_proxies,
                'count': len(self.working_proxies),
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }, f, indent=2)
    
    def load_proxies(self, filename='working_proxies.json'):
        """Load proxies from file"""
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            if isinstance(data, list):
                self.working_proxies = data
            else:
                self.working_proxies = data.get('proxies', [])
            
            return True
        except:
            return False
    
    def get_stats(self):
        """Get statistics"""
        total_proxies = len(self.proxies)
        auth_count = sum(1 for p in self.working_proxies if p.get('username'))
        
        return {
            'total_scraped': total_proxies,
            'working': len(self.working_proxies),
            'authenticated': auth_count,
            'free': len(self.working_proxies) - auth_count,
            'success_rate': f"{(len(self.working_proxies) / total_proxies * 100):.1f}%" if total_proxies else "0%",
            'total_requests': self.stats['total_requests'],
            'successful_requests': self.stats['successful_requests'],
            'failed_requests': self.stats['failed_requests']
        }
