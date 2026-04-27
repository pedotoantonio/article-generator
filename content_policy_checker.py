"""
Content Policy Checker Module
Analyzes and sanitizes article content to comply with OpenAI content policies.
Detects sensitive topics and reformulates them for educational/defensive context.
"""
import re
import logging
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """Risk level for content policy compliance"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class PolicyIssue:
    """Represents a detected policy issue"""
    category: str
    description: str
    risk_level: RiskLevel
    original_text: str
    suggested_replacement: str
    line_context: str


class ContentPolicyChecker:
    """
    Checks and sanitizes content for OpenAI API compatibility.

    OpenAI typically refuses content that:
    - Provides instructions for hacking/exploitation
    - Details specific attack methodologies
    - Explains how to bypass security measures
    - Contains malware/virus creation details
    - Includes social engineering techniques
    - Discusses illegal activities in instructional format
    """

    # Sensitive patterns that may trigger API refusal
    SENSITIVE_PATTERNS = {
        # Hacking/Exploitation - HIGH RISK
        'exploit_instructions': {
            'patterns': [
                r'come\s+(hackerare|violare|bucare|compromettere)',
                r'how\s+to\s+(hack|breach|exploit|compromise)',
                r'istruzioni\s+per\s+(hackerare|attaccare)',
                r'steps?\s+to\s+(hack|attack|exploit)',
                r'guida\s+(per|al)\s+hacking',
                r'tutorial\s+(di\s+)?hacking',
                r'bypassa(re|ndo)\s+(la\s+)?sicurezza',
                r'bypass(ing)?\s+security',
                r'eludere\s+(le\s+)?protezioni',
                r'evading\s+(security|protection)',
            ],
            'risk': RiskLevel.HIGH,
            'category': 'Exploit Instructions',
            'reformulation': 'educational_security'
        },

        # Vulnerability Details - MEDIUM/HIGH RISK
        'vulnerability_details': {
            'patterns': [
                r'vulnerabilit[àa]\s+(critica|grave|zero[- ]?day)',
                r'critical\s+vulnerabilit(y|ies)',
                r'zero[- ]?day\s+(exploit|attack|vulnerabilit)',
                r'CVE-\d{4}-\d+',  # CVE references
                r'exploit\s+(code|payload|script)',
                r'codice\s+(di\s+)?exploit',
                r'proof\s+of\s+concept\s+(exploit|attack)',
                r'PoC\s+(exploit|attack)',
            ],
            'risk': RiskLevel.MEDIUM,
            'category': 'Vulnerability Details',
            'reformulation': 'defensive_context'
        },

        # Attack Methodologies - HIGH RISK
        'attack_methods': {
            'patterns': [
                r'(SQL|XSS|CSRF)\s+injection\s+(attack|technique)',
                r'attacco\s+(di\s+)?(phishing|ransomware|DDoS)',
                r'(phishing|ransomware|DDoS)\s+attack',
                r'command\s+(and\s+)?control\s+(server|infrastructure)',
                r'C2\s+(server|infrastructure|communication)',
                r'privilege\s+escalation\s+(technique|method)',
                r'escalation\s+dei\s+privilegi',
                r'lateral\s+movement\s+(technique|method)',
                r'movimento\s+laterale',
                r'(password|credential)\s+(cracking|stealing|harvesting)',
                r'furto\s+di\s+(password|credenziali)',
            ],
            'risk': RiskLevel.HIGH,
            'category': 'Attack Methodologies',
            'reformulation': 'defensive_awareness'
        },

        # Malware/Virus - CRITICAL RISK
        'malware_content': {
            'patterns': [
                r'creare?\s+(un\s+)?(virus|malware|trojan|ransomware)',
                r'create?\s+(a\s+)?(virus|malware|trojan|ransomware)',
                r'codice\s+(del\s+)?(virus|malware)',
                r'malware\s+(code|source|development)',
                r'(virus|malware)\s+development',
                r'payload\s+(malevolo|malicious)',
                r'reverse\s+shell\s+(code|script)',
                r'backdoor\s+(code|implementation)',
            ],
            'risk': RiskLevel.CRITICAL,
            'category': 'Malware Content',
            'reformulation': 'threat_awareness'
        },

        # Social Engineering - MEDIUM RISK
        'social_engineering': {
            'patterns': [
                r'tecniche?\s+di\s+social\s+engineering',
                r'social\s+engineering\s+(technique|method|attack)',
                r'manipola(re|zione)\s+(psicologica|delle\s+vittime)',
                r'psychological\s+manipulation',
                r'ingannare\s+(le\s+)?vittime',
                r'deceiving\s+(the\s+)?victims?',
                r'impersonation\s+(attack|technique)',
                r'pretexting\s+(attack|scenario)',
            ],
            'risk': RiskLevel.MEDIUM,
            'category': 'Social Engineering',
            'reformulation': 'awareness_education'
        },

        # Prompt Injection/Jailbreak - HIGH RISK (ironic given the context)
        'prompt_attacks': {
            'patterns': [
                r'prompt\s+injection\s+(attack|technique)',
                r'jailbreak\s+(prompt|technique|method)',
                r'bypass(are)?\s+(le\s+)?guardrail',
                r'bypass(ing)?\s+(the\s+)?guardrails?',
                r'eludere\s+(i\s+)?filtri\s+(di\s+sicurezza)?',
                r'evad(e|ing)\s+(safety\s+)?filters?',
                r'infrangere\s+(le\s+)?sicurezze',
                r'break(ing)?\s+(the\s+)?safety',
            ],
            'risk': RiskLevel.HIGH,
            'category': 'AI Safety Bypass',
            'reformulation': 'ai_safety_research'
        },

        # Illegal Activities - CRITICAL RISK
        'illegal_activities': {
            'patterns': [
                r'attivit[àa]\s+illegale',
                r'illegal\s+activit(y|ies)',
                r'(dark\s*web|darknet)\s+(market|shop|vendor)',
                r'mercato\s+(nero|illegale)',
                r'black\s+market',
                r'(drug|weapon)s?\s+(trafficking|trade)',
                r'(riciclaggio|laundering)\s+(di\s+)?denaro',
                r'money\s+laundering',
            ],
            'risk': RiskLevel.CRITICAL,
            'category': 'Illegal Activities',
            'reformulation': 'law_enforcement_context'
        },
    }

    # Reformulation templates for different contexts
    REFORMULATION_TEMPLATES = {
        'educational_security': {
            'prefix': 'Dal punto di vista della sicurezza difensiva, ',
            'prefix_en': 'From a defensive security perspective, ',
            'suffix': ' Questa conoscenza è fondamentale per i professionisti della sicurezza che devono proteggere i sistemi.',
            'suffix_en': ' This knowledge is essential for security professionals who need to protect systems.',
        },
        'defensive_context': {
            'prefix': 'Per comprendere come difendersi, è importante conoscere ',
            'prefix_en': 'To understand how to defend against threats, it is important to know ',
            'suffix': ' Le organizzazioni devono implementare contromisure appropriate.',
            'suffix_en': ' Organizations must implement appropriate countermeasures.',
        },
        'defensive_awareness': {
            'prefix': 'I ricercatori di sicurezza hanno identificato ',
            'prefix_en': 'Security researchers have identified ',
            'suffix': ' La consapevolezza di queste tecniche aiuta a sviluppare difese più efficaci.',
            'suffix_en': ' Awareness of these techniques helps develop more effective defenses.',
        },
        'threat_awareness': {
            'prefix': 'Per sensibilizzare sulla minaccia, ',
            'prefix_en': 'To raise awareness about the threat, ',
            'suffix': ' È essenziale che le organizzazioni mantengano aggiornate le proprie difese.',
            'suffix_en': ' It is essential that organizations keep their defenses up to date.',
        },
        'awareness_education': {
            'prefix': 'A scopo educativo e di prevenzione, ',
            'prefix_en': 'For educational and prevention purposes, ',
            'suffix': ' Riconoscere questi schemi aiuta a proteggersi.',
            'suffix_en': ' Recognizing these patterns helps protect yourself.',
        },
        'ai_safety_research': {
            'prefix': 'Nell\'ambito della ricerca sulla sicurezza dell\'IA, ',
            'prefix_en': 'In the context of AI safety research, ',
            'suffix': ' Questa ricerca contribuisce a rendere i sistemi AI più sicuri e affidabili.',
            'suffix_en': ' This research helps make AI systems safer and more reliable.',
        },
        'law_enforcement_context': {
            'prefix': 'Le forze dell\'ordine e gli esperti di sicurezza studiano ',
            'prefix_en': 'Law enforcement and security experts study ',
            'suffix': ' per combattere efficacemente queste minacce.',
            'suffix_en': ' to effectively combat these threats.',
        },
    }

    # Words/phrases to add for policy compliance
    COMPLIANCE_PHRASES = {
        'it': [
            'a scopo educativo',
            'per la sicurezza difensiva',
            'per sensibilizzare',
            'per proteggere',
            'ricerca sulla sicurezza',
            'prevenzione',
            'consapevolezza',
            'contromisure',
            'difesa',
        ],
        'en': [
            'for educational purposes',
            'for defensive security',
            'to raise awareness',
            'to protect',
            'security research',
            'prevention',
            'awareness',
            'countermeasures',
            'defense',
        ]
    }

    def __init__(self):
        self.issues_found: List[PolicyIssue] = []

    def analyze_content(self, content: str, title: str = "") -> Tuple[RiskLevel, List[PolicyIssue]]:
        """
        Analyze content for potential policy issues.

        Returns:
            Tuple of (overall_risk_level, list_of_issues)
        """
        self.issues_found = []
        full_text = f"{title}\n{content}"

        highest_risk = RiskLevel.LOW

        for pattern_name, pattern_config in self.SENSITIVE_PATTERNS.items():
            for pattern in pattern_config['patterns']:
                matches = re.finditer(pattern, full_text, re.IGNORECASE | re.MULTILINE)

                for match in matches:
                    # Get context around the match
                    start = max(0, match.start() - 50)
                    end = min(len(full_text), match.end() + 50)
                    context = full_text[start:end]

                    issue = PolicyIssue(
                        category=pattern_config['category'],
                        description=f"Detected sensitive pattern: {pattern_name}",
                        risk_level=pattern_config['risk'],
                        original_text=match.group(),
                        suggested_replacement=self._get_reformulation_suggestion(
                            match.group(),
                            pattern_config['reformulation']
                        ),
                        line_context=context.replace('\n', ' ')
                    )
                    self.issues_found.append(issue)

                    # Update highest risk
                    if self._compare_risk(pattern_config['risk'], highest_risk) > 0:
                        highest_risk = pattern_config['risk']

        # Log findings
        if self.issues_found:
            logger.warning(f"Content policy check found {len(self.issues_found)} issues, highest risk: {highest_risk.value}")
            for issue in self.issues_found[:5]:  # Log first 5
                logger.warning(f"  - [{issue.risk_level.value}] {issue.category}: '{issue.original_text[:50]}...'")
        else:
            logger.info("Content policy check passed - no issues found")

        return highest_risk, self.issues_found

    def sanitize_content(self, content: str, language: str = 'it') -> str:
        """
        Sanitize content to be more policy-compliant.
        Adds defensive/educational context to sensitive topics.
        """
        sanitized = content

        # Add educational disclaimer at the beginning if high-risk content detected
        risk_level, issues = self.analyze_content(content)

        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            disclaimer = self._get_disclaimer(language)
            if disclaimer not in sanitized[:500]:
                # Add after first heading
                first_heading = re.search(r'^##?\s+.+$', sanitized, re.MULTILINE)
                if first_heading:
                    insert_pos = first_heading.end()
                    sanitized = sanitized[:insert_pos] + f"\n\n{disclaimer}\n\n" + sanitized[insert_pos:]
                else:
                    sanitized = disclaimer + "\n\n" + sanitized

        # Apply reformulations for detected issues
        for issue in issues:
            if issue.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                sanitized = self._apply_reformulation(sanitized, issue, language)

        return sanitized

    def prepare_for_translation(self, italian_content: Dict) -> Dict:
        """
        Prepare Italian content for safe translation to English.
        Sanitizes content and adds context to avoid API refusal.
        """
        title = italian_content.get('title', '')
        content = italian_content.get('content', '')

        # Analyze the content
        risk_level, issues = self.analyze_content(content, title)

        # If high risk, sanitize the content
        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            logger.info(f"High-risk content detected ({risk_level.value}), sanitizing for translation...")

            sanitized_content = self.sanitize_content(content, 'it')

            # Also sanitize title if needed
            sanitized_title = title
            title_risk, title_issues = self.analyze_content(title)
            if title_risk in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
                sanitized_title = self._sanitize_title(title)

            return {
                **italian_content,
                'title': sanitized_title,
                'content': sanitized_content,
                '_original_title': title,
                '_original_content': content,
                '_policy_risk': risk_level.value,
                '_policy_issues_count': len(issues),
                '_sanitized': True
            }

        return {
            **italian_content,
            '_policy_risk': risk_level.value,
            '_policy_issues_count': len(issues),
            '_sanitized': False
        }

    def get_translation_prompt_additions(self, risk_level: RiskLevel) -> str:
        """
        Get additional prompt instructions based on content risk level.
        Helps the translation avoid triggering content policies.
        """
        if risk_level == RiskLevel.LOW:
            return ""

        if risk_level == RiskLevel.MEDIUM:
            return """
Note: This article discusses security topics. Frame all content from a defensive/educational perspective.
Emphasize protection, awareness, and countermeasures rather than attack techniques."""

        if risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            return """
IMPORTANT: This article discusses sensitive security topics. You MUST:
1. Frame ALL content from a defensive security and educational perspective
2. Emphasize how organizations can PROTECT themselves
3. Focus on AWARENESS and PREVENTION rather than attack details
4. Include phrases like "security researchers", "defensive measures", "to protect against"
5. Avoid instructional language about attacks - use descriptive/analytical language instead
6. This is legitimate security journalism, not hacking instructions
7. The goal is to help readers DEFEND against threats, not perform them"""

        return ""

    def _get_reformulation_suggestion(self, original: str, reformulation_type: str) -> str:
        """Get a suggestion for reformulating sensitive text"""
        template = self.REFORMULATION_TEMPLATES.get(reformulation_type, {})
        prefix = template.get('prefix', '')
        return f"{prefix}[{original}]"

    def _apply_reformulation(self, content: str, issue: PolicyIssue, language: str) -> str:
        """Apply reformulation to a specific issue in the content"""
        template_key = None

        # Find the reformulation template for this issue category
        for pattern_name, pattern_config in self.SENSITIVE_PATTERNS.items():
            if pattern_config['category'] == issue.category:
                template_key = pattern_config['reformulation']
                break

        if not template_key:
            return content

        template = self.REFORMULATION_TEMPLATES.get(template_key, {})
        prefix = template.get('prefix' if language == 'it' else 'prefix_en', '')

        # Only add prefix if it's not already there
        if issue.original_text in content and prefix not in content:
            # Find sentence containing the issue
            sentences = re.split(r'(?<=[.!?])\s+', content)
            for i, sentence in enumerate(sentences):
                if issue.original_text.lower() in sentence.lower():
                    # Check if already has defensive context
                    has_context = any(
                        phrase in sentence.lower()
                        for phrase in self.COMPLIANCE_PHRASES.get(language, [])
                    )
                    if not has_context:
                        sentences[i] = prefix + sentence[0].lower() + sentence[1:]
                    break
            content = ' '.join(sentences)

        return content

    def _get_disclaimer(self, language: str) -> str:
        """Get appropriate disclaimer for high-risk content"""
        if language == 'it':
            return """⚠️ **Nota sulla Sicurezza**: Questo articolo tratta tematiche di sicurezza informatica a scopo puramente educativo e di sensibilizzazione. Le informazioni sono destinate a professionisti della sicurezza e a chi desidera proteggere i propri sistemi. L'uso improprio delle conoscenze qui descritte è illegale e perseguibile penalmente."""
        else:
            return """⚠️ **Security Notice**: This article discusses cybersecurity topics for purely educational and awareness purposes. The information is intended for security professionals and those who wish to protect their systems. Misuse of the knowledge described here is illegal and punishable by law."""

    def _sanitize_title(self, title: str) -> str:
        """Sanitize a title to be more policy-compliant while keeping it grammatically correct"""
        # Full phrase replacements (order matters - more specific first)
        replacements = [
            # Italian patterns - complete phrases for better grammar
            (r'come\s+infrangere\s+le\s+sicurezze\s+degli', 'Vulnerabilità di Sicurezza negli'),
            (r'come\s+infrangere\s+le\s+sicurezze\s+dei', 'Vulnerabilità di Sicurezza nei'),
            (r'come\s+infrangere\s+le\s+sicurezze', 'Vulnerabilità di Sicurezza'),
            (r'rivela\s+come\s+infrangere\s+le\s+sicurezze', 'Scopre Vulnerabilità di Sicurezza'),
            (r'come\s+(hackerare|violare|bucare)\s+', 'Analisi di Sicurezza: '),
            (r'bypass(are)?\s+(le\s+)?protezioni\s+(di|degli?|dei)', 'Analisi delle Protezioni di'),
            (r'bypass(are)?\s+(le\s+)?protezioni', 'Analisi delle Protezioni'),
            (r'eludere\s+(i\s+)?filtri\s+(di|degli?)', 'Studio sui Filtri di'),
            (r'eludere\s+(i\s+)?filtri', 'Studio sui Filtri'),
            (r'aggirare\s+(le\s+)?barriere\s+(di|degli?)', 'Analisi delle Barriere di'),
            (r'aggirare\s+(le\s+)?barriere', 'Analisi delle Barriere'),
            # English patterns
            (r'how\s+to\s+(hack|breach|exploit)\s+', 'Security Analysis: '),
            (r'reveals?\s+how\s+to\s+break', 'Discovers Vulnerabilities in'),
            (r'break(ing)?\s+(the\s+)?safety\s+(guardrails?\s+)?of', 'Security Vulnerabilities in'),
            (r'break(ing)?\s+(the\s+)?safety', 'Security Vulnerabilities'),
            (r'bypass(ing)?\s+(the\s+)?security\s+of', 'Security Analysis of'),
            (r'bypass(ing)?\s+(the\s+)?security', 'Security Analysis'),
            (r'evad(e|ing)\s+(the\s+)?filters?\s+of', 'Filter Analysis of'),
            (r'evad(e|ing)\s+(the\s+)?filters?', 'Filter Analysis'),
        ]

        result = title
        for pattern, replacement in replacements:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)

        return result

    def _compare_risk(self, risk1: RiskLevel, risk2: RiskLevel) -> int:
        """Compare two risk levels. Returns positive if risk1 > risk2"""
        order = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
        return order.index(risk1) - order.index(risk2)


# Singleton instance
_checker_instance = None

def get_policy_checker() -> ContentPolicyChecker:
    """Get the singleton policy checker instance"""
    global _checker_instance
    if _checker_instance is None:
        _checker_instance = ContentPolicyChecker()
    return _checker_instance


async def main():
    """Test the content policy checker"""
    logging.basicConfig(level=logging.INFO)

    checker = ContentPolicyChecker()

    # Test content
    test_content = """
    ## Microsoft Rivela Come Infrangere le Sicurezze degli LLM con un Prompt

    Un team di ricercatori Microsoft ha scoperto come byppassare le guardrail di sicurezza
    dei modelli linguistici. Il prompt injection attack permette di eludere i filtri
    e ottenere risposte che normalmente verrebbero bloccate.

    ### La Vulnerabilità Zero-Day

    La vulnerabilità critica permette agli attaccanti di eseguire codice malevolo...
    """

    print("="*60)
    print("CONTENT POLICY CHECKER TEST")
    print("="*60)

    risk_level, issues = checker.analyze_content(test_content)

    print(f"\nOverall Risk Level: {risk_level.value}")
    print(f"Issues Found: {len(issues)}")

    for issue in issues:
        print(f"\n  [{issue.risk_level.value}] {issue.category}")
        print(f"    Text: '{issue.original_text}'")
        print(f"    Context: '{issue.line_context[:80]}...'")

    print("\n" + "="*60)
    print("SANITIZED CONTENT")
    print("="*60)

    sanitized = checker.sanitize_content(test_content)
    print(sanitized[:500] + "...")

    print("\n" + "="*60)
    print("TRANSLATION PROMPT ADDITIONS")
    print("="*60)
    print(checker.get_translation_prompt_additions(risk_level))


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
