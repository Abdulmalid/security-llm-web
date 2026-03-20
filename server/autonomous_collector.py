"""
Autonomous Data Collector for Security LLM
Automatically collects bug bounty reports from multiple platforms
Runs on a schedule to keep the knowledge base up-to-date
"""

import os
import json
import requests
import logging
from datetime import datetime, timedelta
from pathlib import Path
import faiss
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Any
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AutonomousCollector:
    """Collects and indexes security reports from multiple sources"""
    
    def __init__(self, data_dir: str = "data", models_dir: str = "models"):
        self.data_dir = Path(data_dir)
        self.models_dir = Path(models_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
        self.data_file = self.data_dir / "processed_reports.json"
        self.index_file = self.data_dir / "security_reports.index"
        self.load_existing_data()
    
    def load_existing_data(self):
        """Load existing processed reports and FAISS index"""
        self.reports = []
        if self.data_file.exists():
            with open(self.data_file, "r") as f:
                self.reports = json.load(f)
            logger.info(f"Loaded {len(self.reports)} existing reports")
    
    def collect_hackerone_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Collect public HackerOne reports"""
        logger.info("Collecting HackerOne reports...")
        new_reports = []
        
        try:
            # Using public CSV from GitHub mirror
            url = "https://raw.githubusercontent.com/besioo/hackerone/main/reports.csv"
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                lines = response.text.strip().split('\n')
                for i, line in enumerate(lines[:limit]):
                    try:
                        parts = line.split(',')
                        if len(parts) >= 3:
                            report_id, url, title = parts[0].strip(), parts[1].strip(), parts[2].strip()
                            
                            # Check if report already exists
                            if not any(r["metadata"].get("report_id") == report_id for r in self.reports):
                                report = {
                                    "text": f"Title: {title}\nSource: HackerOne\nReport ID: {report_id}",
                                    "metadata": {
                                        "source": "HackerOne",
                                        "title": title,
                                        "report_id": report_id,
                                        "url": url,
                                        "collected_at": datetime.now().isoformat()
                                    }
                                }
                                new_reports.append(report)
                    except Exception as e:
                        logger.warning(f"Error parsing HackerOne report: {e}")
                        continue
            
            logger.info(f"Collected {len(new_reports)} new HackerOne reports")
        except Exception as e:
            logger.error(f"Error collecting HackerOne reports: {e}")
        
        return new_reports
    
    def collect_immunefi_reports(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Collect Immunefi audit competition reports"""
        logger.info("Collecting Immunefi reports...")
        new_reports = []
        
        try:
            # Immunefi GitHub API for past audit competitions
            url = "https://api.github.com/repos/immunefi-team/Past-Audit-Competitions/contents/"
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                files = response.json()
                for file_info in files[:limit]:
                    if file_info.get("type") == "file" and file_info["name"].endswith(".md"):
                        try:
                            # Download the file
                            file_response = requests.get(file_info["download_url"], timeout=30)
                            if file_response.status_code == 200:
                                content = file_response.text[:500]  # First 500 chars
                                
                                report = {
                                    "text": f"Title: {file_info['name']}\nSource: Immunefi\nContent: {content}",
                                    "metadata": {
                                        "source": "Immunefi",
                                        "title": file_info["name"],
                                        "url": file_info["html_url"],
                                        "collected_at": datetime.now().isoformat()
                                    }
                                }
                                new_reports.append(report)
                        except Exception as e:
                            logger.warning(f"Error collecting Immunefi report: {e}")
                            continue
            
            logger.info(f"Collected {len(new_reports)} new Immunefi reports")
        except Exception as e:
            logger.error(f"Error collecting Immunefi reports: {e}")
        
        return new_reports
    
    def collect_hackenproof_reports(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Collect HackenProof bug bounty reports"""
        logger.info("Collecting HackenProof reports...")
        new_reports = []
        
        try:
            # HackenProof uses public GitHub repositories
            url = "https://api.github.com/repos/hackenproof-public/contents/"
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                items = response.json()
                for item in items[:limit]:
                    if item.get("type") == "file":
                        try:
                            file_response = requests.get(item["download_url"], timeout=30)
                            if file_response.status_code == 200:
                                content = file_response.text[:500]
                                
                                report = {
                                    "text": f"Title: {item['name']}\nSource: HackenProof\nContent: {content}",
                                    "metadata": {
                                        "source": "HackenProof",
                                        "title": item["name"],
                                        "url": item["html_url"],
                                        "collected_at": datetime.now().isoformat()
                                    }
                                }
                                new_reports.append(report)
                        except Exception as e:
                            logger.warning(f"Error collecting HackenProof report: {e}")
                            continue
            
            logger.info(f"Collected {len(new_reports)} new HackenProof reports")
        except Exception as e:
            logger.error(f"Error collecting HackenProof reports: {e}")
        
        return new_reports
    
    def collect_cve_reports(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Collect CVE security reports from NVD"""
        logger.info("Collecting CVE reports...")
        new_reports = []
        
        try:
            # NVD API for recent CVEs
            url = "https://services.nvd.nist.gov/rest/json/cves/2.0"
            params = {
                "resultsPerPage": limit,
                "sortBy": "published",
                "orderBy": "desc"
            }
            response = requests.get(url, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                for vulnerability in data.get("vulnerabilities", [])[:limit]:
                    try:
                        cve = vulnerability.get("cve", {})
                        cve_id = cve.get("id", "Unknown")
                        description = cve.get("descriptions", [{}])[0].get("value", "No description")
                        
                        report = {
                            "text": f"CVE ID: {cve_id}\nDescription: {description[:300]}",
                            "metadata": {
                                "source": "NVD",
                                "title": cve_id,
                                "url": f"https://nvd.nist.gov/vuln/detail/{cve_id}",
                                "collected_at": datetime.now().isoformat()
                            }
                        }
                        new_reports.append(report)
                    except Exception as e:
                        logger.warning(f"Error parsing CVE report: {e}")
                        continue
            
            logger.info(f"Collected {len(new_reports)} new CVE reports")
        except Exception as e:
            logger.error(f"Error collecting CVE reports: {e}")
        
        return new_reports
    
    def update_knowledge_base(self):
        """Collect from all sources and update the knowledge base"""
        logger.info("Starting autonomous data collection...")
        
        all_new_reports = []
        
        # Collect from all sources
        all_new_reports.extend(self.collect_hackerone_reports(limit=50))
        time.sleep(1)  # Rate limiting
        
        all_new_reports.extend(self.collect_immunefi_reports(limit=30))
        time.sleep(1)
        
        all_new_reports.extend(self.collect_hackenproof_reports(limit=30))
        time.sleep(1)
        
        all_new_reports.extend(self.collect_cve_reports(limit=30))
        
        if all_new_reports:
            logger.info(f"Collected {len(all_new_reports)} new reports total")
            
            # Add to existing reports
            self.reports.extend(all_new_reports)
            
            # Save updated reports
            with open(self.data_file, "w") as f:
                json.dump(self.reports, f)
            logger.info(f"Saved {len(self.reports)} total reports")
            
            # Rebuild FAISS index
            self.rebuild_index()
        else:
            logger.info("No new reports collected")
    
    def rebuild_index(self):
        """Rebuild the FAISS index with all reports"""
        logger.info("Rebuilding FAISS index...")
        
        if not self.reports:
            logger.warning("No reports to index")
            return
        
        try:
            texts = [report["text"] for report in self.reports]
            embeddings = self.embedding_model.encode(texts, show_progress_bar=True)
            
            dimension = embeddings.shape[1]
            index = faiss.IndexFlatL2(dimension)
            index.add(embeddings.astype('float32'))
            
            faiss.write_index(index, str(self.index_file))
            logger.info(f"Index rebuilt with {len(self.reports)} reports")
        except Exception as e:
            logger.error(f"Error rebuilding index: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        sources = {}
        for report in self.reports:
            source = report["metadata"]["source"]
            sources[source] = sources.get(source, 0) + 1
        
        return {
            "total_reports": len(self.reports),
            "by_source": sources,
            "last_updated": datetime.now().isoformat()
        }

def run_autonomous_collection():
    """Run the autonomous collector (can be called by scheduler)"""
    collector = AutonomousCollector()
    collector.update_knowledge_base()
    stats = collector.get_stats()
    logger.info(f"Collection complete. Stats: {stats}")

if __name__ == "__main__":
    run_autonomous_collection()
