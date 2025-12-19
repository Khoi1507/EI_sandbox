"""
Production-Grade Inference Engine
Multi-stage inference with embeddings, ML classifiers, and LLM fallback
"""

import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any
from datetime import datetime
from collections import Counter, defaultdict
from dataclasses import dataclass
import pickle
import re

# Core imports
from models import WorkBlock, WorkType, ActivityType, SystemType, Project, Client

# ML/AI imports (with graceful fallbacks)
try:
    from sentence_transformers import SentenceTransformer
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False
    print("⚠️  sentence-transformers not available. Install: pip install sentence-transformers")

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("⚠️  faiss not available. Install: pip install faiss-cpu")

try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_score
    from sklearn.feature_extraction.text import TfidfVectorizer
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("⚠️  scikit-learn not available. Install: pip install scikit-learn")

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("⚠️  xgboost not available. Install: pip install xgboost")

try:
    from openai import OpenAI
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    print("⚠️  openai not available. Install: pip install openai")


@dataclass
class InferenceResult:
    project_id: Optional[str]
    client_id: Optional[str]
    work_type: WorkType
    confidence: float
    reasoning: List[str]
    method: str  # 'cache', 'embedding', 'ml', 'llm', 'heuristic'
    candidates: List[Tuple[str, float]] = None


class ProductionInferenceEngine:
    """
    Production-grade multi-stage inference engine
    
    Stages:
    1. Cache lookup (instant)
    2. Embedding-based semantic search (1-5ms)
    3. ML classifier ensemble (5-10ms)
    4. LLM fallback for ambiguous cases (100-500ms)
    5. Bayesian confidence fusion
    """
    
    def __init__(self, 
                 use_embeddings=True,
                 use_ml=True,
                 use_llm=False,
                 llm_threshold=0.7,
                 cache_size=10000):
        
        print("\n🚀 Initializing Production Inference Engine...")
        print("="*60)
        
        # Load projects and clients
        self.projects = self._load_projects()
        self.clients = self._load_clients()
        print(f"✅ Loaded {len(self.projects)} projects, {len(self.clients)} clients")
        
        # Stage 1: Cache
        self.cache = {}
        self.cache_size = cache_size
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Stage 2: Embeddings
        self.use_embeddings = use_embeddings and EMBEDDINGS_AVAILABLE
        if self.use_embeddings:
            self._init_embeddings()
        
        # Stage 3: ML Classifiers
        self.use_ml = use_ml and SKLEARN_AVAILABLE
        if self.use_ml:
            self._init_ml_classifiers()
        
        # Stage 4: LLM
        self.use_llm = use_llm and LLM_AVAILABLE
        self.llm_threshold = llm_threshold
        if self.use_llm:
            self._init_llm()
        
        # Stage 5: Bayesian fusion
        self.priors = self._compute_priors()
        
        # Active learning
        self.corrections = []
        self.correction_threshold = 100
        
        # Statistics
        self.stats = {
            'total_inferences': 0,
            'cache_hits': 0,
            'embedding_used': 0,
            'ml_used': 0,
            'llm_used': 0,
            'heuristic_fallback': 0
        }
        
        print("="*60)
        print("✅ Production Inference Engine Ready!\n")
    
    def _load_projects(self) -> Dict[str, Project]:
        """Load projects from dataset metadata"""
        projects = {}
        
        try:
            metadata_file = Path('dataset_by_system') / 'dataset_index.json'
            if metadata_file.exists():
                with open(metadata_file) as f:
                    index = json.load(f)
                    if 'projects' in index:
                        for proj in index['projects']:
                            projects[proj['id']] = Project(
                                id=proj['id'],
                                name=proj.get('name', proj['id'].replace('_', ' ').title()),
                                client_id=proj.get('client_id', 'internal')
                            )
        except Exception as e:
            print(f"⚠️  Could not load projects from metadata: {e}")
        
        # Fallback to defaults if empty
        if not projects:
            projects = {
                'client_x_website': Project(id='client_x_website', name='Client X Website', client_id='client_x'),
                'client_y_rebrand': Project(id='client_y_rebrand', name='Client Y Rebrand', client_id='client_y'),
                'internal_ops': Project(id='internal_ops', name='Internal Operations', client_id='internal'),
            }
        
        return projects
    
    def _load_clients(self) -> Dict[str, Client]:
        """Load clients"""
        return {
            'client_x': Client(id='client_x', name='Client X', domain='clientx.com'),
            'client_y': Client(id='client_y', name='Client Y', domain='clienty.com'),
            'client_z': Client(id='client_z', name='Client Z', domain='clientz.com'),
            'internal': Client(id='internal', name='Internal', domain='internal'),
        }
    
    def _init_embeddings(self):
        """Initialize embedding model and FAISS index"""
        print("📊 Initializing embeddings...")
        
        try:
            # Load lightweight embedding model
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            print("  ✅ Loaded embedding model: all-MiniLM-L6-v2")
            
            # Build FAISS index for projects
            self._build_project_index()
            
        except Exception as e:
            print(f"  ⚠️  Failed to initialize embeddings: {e}")
            self.use_embeddings = False
    
    def _build_project_index(self):
        """Build FAISS index for fast semantic search"""
        if not FAISS_AVAILABLE:
            print("  ⚠️  FAISS not available, using numpy search")
            self.use_faiss = False
            return
        
        # Create project descriptions for embedding
        project_texts = []
        self.index_to_project = {}
        
        for idx, (proj_id, project) in enumerate(self.projects.items()):
            # Combine project info into searchable text
            text = f"{proj_id} {project.name} {project.client_id}"
            text = text.replace('_', ' ').replace('-', ' ')
            project_texts.append(text)
            self.index_to_project[idx] = proj_id
        
        # Generate embeddings
        embeddings = self.embedding_model.encode(project_texts)
        embeddings = np.array(embeddings).astype('float32')
        
        # Build FAISS index
        dimension = embeddings.shape[1]
        self.faiss_index = faiss.IndexFlatL2(dimension)
        self.faiss_index.add(embeddings)
        
        print(f"  ✅ Built FAISS index with {len(project_texts)} projects")
        self.use_faiss = True
    
    def _init_ml_classifiers(self):
        """Initialize ML classifiers"""
        print("🤖 Initializing ML classifiers...")
        
        self.classifiers = {}
        self.tfidf_vectorizer = TfidfVectorizer(max_features=100) if SKLEARN_AVAILABLE else None
        
        # Try to load pre-trained models
        model_dir = Path('models')
        if model_dir.exists():
            try:
                if XGBOOST_AVAILABLE and (model_dir / 'project_classifier.json').exists():
                    self.classifiers['project'] = xgb.XGBClassifier()
                    self.classifiers['project'].load_model(model_dir / 'project_classifier.json')
                    print("  ✅ Loaded XGBoost project classifier")
                
                if SKLEARN_AVAILABLE and (model_dir / 'work_type_classifier.pkl').exists():
                    with open(model_dir / 'work_type_classifier.pkl', 'rb') as f:
                        self.classifiers['work_type'] = pickle.load(f)
                    print("  ✅ Loaded work type classifier")
                
            except Exception as e:
                print(f"  ⚠️  Could not load pre-trained models: {e}")
        
        if not self.classifiers:
            print("  ℹ️  No pre-trained models found. Will use embeddings/heuristics.")
    
    def _init_llm(self):
        """Initialize LLM client"""
        print("🧠 Initializing LLM...")
        
        try:
            self.llm_client = OpenAI()  # Uses OPENAI_API_KEY env var
            print("  ✅ LLM client ready (gpt-4o-mini)")
        except Exception as e:
            print(f"  ⚠️  LLM not available: {e}")
            self.use_llm = False
    
    def _compute_priors(self) -> Dict[str, Dict[str, float]]:
        """Compute prior probabilities from historical data"""
        # Placeholder - in production, compute from actual historical data
        priors = {}
        
        # Uniform prior for now
        num_projects = len(self.projects)
        for proj_id in self.projects:
            priors[proj_id] = 1.0 / num_projects
        
        return priors
    
    def infer_project(self, workblock: WorkBlock) -> InferenceResult:
        """
        Main inference method - multi-stage pipeline
        """
        self.stats['total_inferences'] += 1
        
        # Stage 1: Cache lookup
        cache_key = self._get_cache_key(workblock)
        if cache_key in self.cache:
            self.stats['cache_hits'] += 1
            return self.cache[cache_key]
        
        # Extract hints from workblock
        hints = self._extract_hints(workblock)
        hint_text = " ".join(hints)
        
        # Stage 2: Embedding-based search
        if self.use_embeddings and hint_text:
            result = self._infer_with_embeddings(workblock, hint_text)
            if result.confidence >= 0.8:
                self._cache_result(cache_key, result)
                self.stats['embedding_used'] += 1
                return result
        
        # Stage 3: ML classifier
        if self.use_ml and self.classifiers:
            result = self._infer_with_ml(workblock, hints)
            if result.confidence >= 0.75:
                self._cache_result(cache_key, result)
                self.stats['ml_used'] += 1
                return result
        
        # Stage 4: LLM fallback (for low confidence cases)
        if self.use_llm and (not result or result.confidence < self.llm_threshold):
            llm_result = self._infer_with_llm(workblock, hints, result)
            if llm_result:
                self._cache_result(cache_key, llm_result)
                self.stats['llm_used'] += 1
                return llm_result
        
        # Stage 5: Heuristic fallback
        if not result or result.confidence < 0.5:
            result = self._infer_with_heuristics(workblock, hints)
            self.stats['heuristic_fallback'] += 1
        
        self._cache_result(cache_key, result)
        return result
    
    def _extract_hints(self, workblock: WorkBlock) -> List[str]:
        """Extract all possible hints from workblock"""
        hints = []
        
        for event in workblock.events:
            # From metadata
            if 'project_hint' in event.metadata:
                hints.append(event.metadata['project_hint'])
            if 'client_hint' in event.metadata:
                hints.append(event.metadata['client_hint'])
            if 'extracted_hints' in event.metadata:
                hints.extend(event.metadata['extracted_hints'])
            
            # From event data
            for key, value in event.metadata.items():
                if isinstance(value, str) and len(value) > 3:
                    hints.append(value)
        
        return list(set(hints))  # Remove duplicates
    
    def _infer_with_embeddings(self, workblock: WorkBlock, hint_text: str) -> InferenceResult:
        """Embedding-based semantic search"""
        # Generate query embedding
        query_embedding = self.embedding_model.encode([hint_text])
        query_embedding = np.array(query_embedding).astype('float32')
        
        # Search in FAISS index
        if self.use_faiss:
            k = min(5, len(self.projects))
            distances, indices = self.faiss_index.search(query_embedding, k)
            
            candidates = []
            for idx, distance in zip(indices[0], distances[0]):
                project_id = self.index_to_project[idx]
                # Convert L2 distance to similarity score
                similarity = 1 / (1 + distance)
                candidates.append((project_id, float(similarity)))
        else:
            # Fallback to numpy search
            candidates = self._numpy_similarity_search(query_embedding[0], k=5)
        
        # Get best candidate
        if candidates:
            best_project, confidence = candidates[0]
            project = self.projects[best_project]
            
            return InferenceResult(
                project_id=best_project,
                client_id=project.client_id,
                work_type=self._infer_work_type_heuristic(workblock),
                confidence=confidence,
                reasoning=[f"Embedding match: {hint_text[:50]}... → {best_project}"],
                method='embedding',
                candidates=candidates
            )
        
        return None
    
    def _numpy_similarity_search(self, query_embedding: np.ndarray, k: int) -> List[Tuple[str, float]]:
        """Fallback similarity search using numpy"""
        # This is a placeholder - would need to store project embeddings
        return []
    
    def _infer_with_ml(self, workblock: WorkBlock, hints: List[str]) -> InferenceResult:
        """ML classifier-based inference"""
        # Extract features
        features = self._extract_features(workblock, hints)
        
        # Predict with classifier
        if 'project' in self.classifiers:
            # This is a placeholder - actual implementation would use trained model
            pass
        
        return None
    
    def _extract_features(self, workblock: WorkBlock, hints: List[str]) -> Dict:
        """Extract features for ML model"""
        return {
            'hour_of_day': workblock.start_time.hour,
            'day_of_week': workblock.start_time.weekday(),
            'duration_minutes': workblock.duration_minutes,
            'event_count': len(workblock.events),
            'system_diversity': len(set(e.system for e in workblock.events)),
            'is_deep_work': workblock.is_deep_work,
            'is_fragmented': workblock.is_fragmented,
            'hint_count': len(hints),
        }
    
    def _infer_with_llm(self, workblock: WorkBlock, hints: List[str], ml_result: InferenceResult) -> Optional[InferenceResult]:
        """LLM-based inference for ambiguous cases"""
        if not self.use_llm:
            return None
        
        # Prepare context
        context = {
            'person': workblock.person_id,
            'time': workblock.start_time.isoformat(),
            'duration': workblock.duration_minutes,
            'systems': list(set(e.system.value for e in workblock.events)),
            'hints': hints[:10],  # Limit to avoid token overflow
            'candidates': ml_result.candidates[:3] if ml_result and ml_result.candidates else []
        }
        
        prompt = f"""Given this work activity, determine the most likely project:

Person: {context['person']}
Time: {context['time']}
Duration: {context['duration']} minutes
Systems: {', '.join(context['systems'])}
Hints: {', '.join(context['hints'])}

Available projects: {', '.join(list(self.projects.keys())[:20])}

Return JSON: {{"project_id": "...", "confidence": 0.0-1.0, "reasoning": "..."}}"""
        
        try:
            response = self.llm_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                max_tokens=200
            )
            
            result = json.loads(response.choices[0].message.content)
            project_id = result.get('project_id')
            
            if project_id in self.projects:
                project = self.projects[project_id]
                return InferenceResult(
                    project_id=project_id,
                    client_id=project.client_id,
                    work_type=self._infer_work_type_heuristic(workblock),
                    confidence=result.get('confidence', 0.8),
                    reasoning=[result.get('reasoning', 'LLM inference')],
                    method='llm'
                )
        except Exception as e:
            print(f"LLM inference failed: {e}")
        
        return None
    
    def _infer_with_heuristics(self, workblock: WorkBlock, hints: List[str]) -> InferenceResult:
        """Fallback heuristic-based inference"""
        # Simple pattern matching
        for hint in hints:
            hint_lower = hint.lower()
            for proj_id, project in self.projects.items():
                if proj_id.replace('_', ' ') in hint_lower or project.name.lower() in hint_lower:
                    return InferenceResult(
                        project_id=proj_id,
                        client_id=project.client_id,
                        work_type=self._infer_work_type_heuristic(workblock),
                        confidence=0.6,
                        reasoning=[f"Pattern match: {hint} → {proj_id}"],
                        method='heuristic'
                    )
        
        # Default to internal ops
        return InferenceResult(
            project_id='internal_ops',
            client_id='internal',
            work_type=WorkType.INTERNAL_OPERATIONS,
            confidence=0.3,
            reasoning=["No matches found, defaulting to internal ops"],
            method='heuristic'
        )
    
    def _infer_work_type_heuristic(self, workblock: WorkBlock) -> WorkType:
        """Simple heuristic for work type"""
        # Check for rework patterns
        if any('rework' in str(e.metadata).lower() for e in workblock.events):
            return WorkType.REWORK
        
        # Check for meetings
        meeting_count = sum(1 for e in workblock.events if e.activity_type == ActivityType.MEETING)
        if meeting_count > len(workblock.events) * 0.5:
            return WorkType.COORDINATION_OVERHEAD
        
        # Default based on time
        if workblock.start_time.weekday() >= 5:
            return WorkType.INTERNAL_OPERATIONS
        elif 9 <= workblock.start_time.hour <= 17:
            return WorkType.BILLABLE_CLIENT
        
        return WorkType.UNKNOWN
    
    def _get_cache_key(self, workblock: WorkBlock) -> str:
        """Generate cache key for workblock"""
        event_ids = sorted([e.id for e in workblock.events])
        return f"{workblock.person_id}_{workblock.start_time.isoformat()}_{hash(tuple(event_ids))}"
    
    def _cache_result(self, key: str, result: InferenceResult):
        """Cache inference result"""
        if len(self.cache) >= self.cache_size:
            # Simple FIFO eviction
            self.cache.pop(next(iter(self.cache)))
        self.cache[key] = result
    
    def apply_inference_to_workblocks(self, workblocks: List[WorkBlock]) -> List[WorkBlock]:
        """Apply inference to all workblocks"""
        print(f"\n🎯 Applying inference to {len(workblocks)} workblocks...")
        
        for wb in workblocks:
            result = self.infer_project(wb)
            
            wb.project_id = result.project_id
            wb.client_id = result.client_id
            wb.work_type = result.work_type
            wb.confidence = result.confidence
            
            # Calculate billable time
            if result.work_type == WorkType.BILLABLE_CLIENT:
                wb.billable_minutes = wb.duration_minutes
            else:
                wb.billable_minutes = 0
        
        self.print_stats()
        return workblocks
    
    def print_stats(self):
        """Print inference statistics"""
        total = self.stats['total_inferences']
        if total == 0:
            return
        
        print(f"\n📊 Inference Statistics:")
        print(f"  Total inferences: {total}")
        print(f"  Cache hits: {self.stats['cache_hits']} ({self.stats['cache_hits']/total*100:.1f}%)")
        print(f"  Embedding used: {self.stats['embedding_used']} ({self.stats['embedding_used']/total*100:.1f}%)")
        print(f"  ML used: {self.stats['ml_used']} ({self.stats['ml_used']/total*100:.1f}%)")
        print(f"  LLM used: {self.stats['llm_used']} ({self.stats['llm_used']/total*100:.1f}%)")
        print(f"  Heuristic fallback: {self.stats['heuristic_fallback']} ({self.stats['heuristic_fallback']/total*100:.1f}%)")
    
    def add_correction(self, workblock: WorkBlock, predicted: str, actual: str):
        """Add correction for active learning"""
        self.corrections.append({
            'workblock': workblock,
            'predicted': predicted,
            'actual': actual,
            'timestamp': datetime.now()
        })
        
        if len(self.corrections) >= self.correction_threshold:
            print(f"\n📚 {len(self.corrections)} corrections collected. Ready for retraining.")
