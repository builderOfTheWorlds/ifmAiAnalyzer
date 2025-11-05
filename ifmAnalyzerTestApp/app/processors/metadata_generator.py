"""
Metadata generator for AI model training
Generates fraud detection and anomaly detection features from transaction data
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from dateutil import parser
import random
import math
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.logger import setup_logger
from app.models import Transaction, Transaction2, UserTransactionHistory, RoutingNumberRisk

logger = setup_logger(__name__)


class MetadataGenerator:
    """
    Generates metadata features for AI/ML fraud detection model training.
    Each method generates a specific feature useful for detecting fraudulent transactions.
    """

    def __init__(self, db_session: Session):
        self.db_session = db_session
        logger.debug("MetadataGenerator initialized")

    def generate_transaction_velocity_1h(self, user_id: str, transaction_datetime: str) -> int:
        """
        Calculate transaction count in the last 1 hour for this user.
        High velocity can indicate account takeover or fraud.
        """
        logger.debug(f"Generating transaction_velocity_1h for user {user_id}")
        try:
            trx_time = parser.parse(transaction_datetime)
            one_hour_ago = trx_time - timedelta(hours=1)

            count = self.db_session.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.transaction_normalized_datetime >= one_hour_ago.isoformat()
            ).count()

            logger.debug(f"transaction_velocity_1h: {count} transactions in last hour")
            return count
        except Exception as e:
            logger.error(f"Error calculating 1h velocity: {e}")
            return 0

    def generate_transaction_velocity_24h(self, user_id: str, transaction_datetime: str) -> int:
        """
        Calculate transaction count in the last 24 hours for this user.
        """
        logger.debug(f"Generating transaction_velocity_24h for user {user_id}")
        try:
            trx_time = parser.parse(transaction_datetime)
            day_ago = trx_time - timedelta(hours=24)

            count = self.db_session.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.transaction_normalized_datetime >= day_ago.isoformat()
            ).count()

            logger.debug(f"transaction_velocity_24h: {count} transactions in last 24 hours")
            return count
        except Exception as e:
            logger.error(f"Error calculating 24h velocity: {e}")
            return 0

    def generate_transaction_velocity_7d(self, user_id: str, transaction_datetime: str) -> int:
        """
        Calculate transaction count in the last 7 days for this user.
        """
        logger.debug(f"Generating transaction_velocity_7d for user {user_id}")
        try:
            trx_time = parser.parse(transaction_datetime)
            week_ago = trx_time - timedelta(days=7)

            count = self.db_session.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.transaction_normalized_datetime >= week_ago.isoformat()
            ).count()

            logger.debug(f"transaction_velocity_7d: {count} transactions in last 7 days")
            return count
        except Exception as e:
            logger.error(f"Error calculating 7d velocity: {e}")
            return 0

    def generate_amount_deviation_score(self, user_id: str, amount: Optional[float] = None) -> float:
        """
        Calculate z-score deviation from user's average transaction amount.
        High deviation suggests unusual behavior.
        Now using actual transaction amounts from the new schema.
        """
        logger.debug(f"Generating amount_deviation_score for user {user_id}")

        # Use provided amount (now available from normalized_original_amount field)
        if amount is None:
            logger.debug(f"amount_deviation_score: 0.0 (no amount provided)")
            return 0.0

        user_history = self.db_session.query(UserTransactionHistory).filter(
            UserTransactionHistory.user_id == user_id
        ).first()

        if user_history and user_history.avg_transaction_amount and user_history.stddev_transaction_amount:
            avg = user_history.avg_transaction_amount
            stddev = user_history.stddev_transaction_amount
            if stddev > 0:
                z_score = abs((amount - avg) / stddev)
                logger.debug(f"amount_deviation_score: {z_score:.2f} (amount={amount}, avg={avg}, stddev={stddev})")
                return round(z_score, 2)

        # Default for new users
        logger.debug(f"amount_deviation_score: 0.0 (no history)")
        return 0.0

    def generate_time_anomaly_score(self, transaction_datetime: str, user_id: str) -> float:
        """
        Score for unusual transaction time (0-1, higher = more unusual).
        Transactions at 3am are more suspicious than 3pm.
        """
        logger.debug(f"Generating time_anomaly_score for transaction at {transaction_datetime}")
        try:
            trx_time = parser.parse(transaction_datetime)
            hour = trx_time.hour

            # Simple anomaly: transactions between 11pm and 5am are suspicious
            if 23 <= hour or hour < 5:
                score = 0.8
            elif 5 <= hour < 7:
                score = 0.5
            else:
                score = 0.1

            logger.debug(f"time_anomaly_score: {score} (hour={hour})")
            return score
        except Exception as e:
            logger.error(f"Error calculating time anomaly: {e}")
            return 0.5

    def generate_geographic_risk_score(self, routing_number: Optional[str]) -> float:
        """
        Geographic risk score based on routing number patterns (0-1).
        Certain regions or institutions have higher fraud rates.
        """
        logger.debug(f"Generating geographic_risk_score for routing {routing_number}")

        if not routing_number:
            logger.debug("geographic_risk_score: 0.5 (no routing number)")
            return 0.5

        # Placeholder: Generate score based on routing number patterns
        # In production, this would use actual geographic fraud databases
        first_two = routing_number[:2] if len(routing_number) >= 2 else "00"

        # Simulate higher risk for certain regions (example: 01-09 federal reserve districts)
        try:
            district = int(first_two)
            if district in [1, 2, 9]:  # Example high-risk districts
                score = 0.7
            elif district in [3, 4, 5]:
                score = 0.3
            else:
                score = 0.5
        except:
            score = 0.5

        logger.debug(f"geographic_risk_score: {score}")
        return score

    def generate_routing_number_risk_score(self, routing_number: Optional[str]) -> float:
        """
        Risk score for known bad routing numbers (0-1).
        Checks against database of flagged routing numbers.
        """
        logger.debug(f"Generating routing_number_risk_score for {routing_number}")

        if not routing_number:
            logger.debug("routing_number_risk_score: 0.5 (no routing number)")
            return 0.5

        # Check database for known routing number risk
        risk_record = self.db_session.query(RoutingNumberRisk).filter(
            RoutingNumberRisk.routing_number == routing_number
        ).first()

        if risk_record:
            score = risk_record.risk_score
            logger.debug(f"routing_number_risk_score: {score} (from database, flagged {risk_record.flagged_count} times)")
            return score

        # Default for unknown routing numbers
        logger.debug("routing_number_risk_score: 0.5 (unknown routing number)")
        return 0.5

    def generate_account_age_days(self, user_id: str, transaction_datetime: str) -> int:
        """
        Calculate account age in days at time of transaction.
        Newer accounts have higher fraud risk.
        """
        logger.debug(f"Generating account_age_days for user {user_id}")

        user_history = self.db_session.query(UserTransactionHistory).filter(
            UserTransactionHistory.user_id == user_id
        ).first()

        if user_history and user_history.account_creation_date:
            trx_time = parser.parse(transaction_datetime)
            age_days = (trx_time - user_history.account_creation_date).days
            logger.debug(f"account_age_days: {age_days}")
            return max(0, age_days)

        # Default for new users
        logger.debug("account_age_days: 0 (new user)")
        return 0

    def generate_payee_first_time_flag(self, user_id: str, payee_account_key: Optional[str],
                                       current_transaction_id: Optional[int] = None) -> bool:
        """
        True if this is the first transaction to this payee.
        First-time payees carry higher risk.
        """
        logger.debug(f"Generating payee_first_time_flag for user {user_id}, payee {payee_account_key}")

        if not payee_account_key:
            logger.debug("payee_first_time_flag: False (no payee)")
            return False

        # Check if user has transacted with this payee before
        # Exclude the current transaction from the count
        query = self.db_session.query(Transaction).join(
            Transaction2, Transaction.id == Transaction2.transaction_id
        ).filter(
            Transaction.user_id == user_id,
            Transaction2.payee_account_key == payee_account_key
        )

        # Exclude current transaction if provided
        if current_transaction_id:
            query = query.filter(Transaction.id != current_transaction_id)

        previous_transactions = query.count()

        is_first_time = (previous_transactions == 0)
        logger.debug(f"payee_first_time_flag: {is_first_time} (previous transactions: {previous_transactions})")
        return is_first_time



    def generate_cross_channel_activity_count(self, user_id: str, transaction_datetime: str) -> int:
        """
        Count of different channels used by user in recent time window.
        Rapid channel switching can indicate account takeover.
        """
        logger.debug(f"Generating cross_channel_activity_count for user {user_id}")

        try:
            trx_time = parser.parse(transaction_datetime)
            day_ago = trx_time - timedelta(hours=24)

            channels = self.db_session.query(Transaction.channel).filter(
                Transaction.user_id == user_id,
                Transaction.transaction_normalized_datetime >= day_ago.isoformat(),
                Transaction.channel.isnot(None)
            ).distinct().all()

            count = len(channels)
            logger.debug(f"cross_channel_activity_count: {count} unique channels in last 24h")
            return count
        except Exception as e:
            logger.error(f"Error calculating cross-channel activity: {e}")
            return 0

    def generate_sequential_pattern_score(self, user_id: str, transaction_key: Optional[str]) -> float:
        """
        Score for sequential transaction patterns (0-1).
        Automated fraud often creates sequential patterns.
        """
        logger.debug(f"Generating sequential_pattern_score for user {user_id}")

        # Placeholder: Analyze transaction keys for sequential patterns
        # In production, would analyze timing, amounts, and account patterns
        if not transaction_key:
            return 0.0

        # Simple heuristic: check if transaction key contains sequential numbers
        import re
        numbers = re.findall(r'\d+', transaction_key)
        if numbers:
            # Check if numbers are sequential
            try:
                nums = [int(n) for n in numbers]
                if len(nums) > 1:
                    diffs = [nums[i+1] - nums[i] for i in range(len(nums)-1)]
                    if all(d == 1 for d in diffs):  # Sequential
                        score = 0.8
                        logger.debug(f"sequential_pattern_score: {score} (detected sequential pattern)")
                        return score
            except:
                pass

        logger.debug(f"sequential_pattern_score: 0.1 (no sequential pattern)")
        return 0.1

    def generate_rounded_amount_flag(self, amount: Optional[float] = None) -> bool:
        """
        True if transaction amount is suspiciously rounded (e.g., exactly $1000.00).
        Fraudsters often use round numbers.
        Now using actual transaction amounts.
        """
        logger.debug(f"Generating rounded_amount_flag for amount {amount}")

        if amount is None:
            logger.debug(f"rounded_amount_flag: False (no amount provided)")
            return False

        # Check if amount is a round number (divisible by 100 or 500)
        is_rounded = (amount % 100 == 0 or amount % 500 == 0) and amount >= 100
        logger.debug(f"rounded_amount_flag: {is_rounded}")
        return is_rounded

    def generate_all_metadata(self, transaction_data: Dict[str, Any], processed_fields: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate all metadata features for the transaction.

        Args:
            transaction_data: Raw transaction JSON
            processed_fields: Processed field data from FieldProcessor

        Returns:
            Dictionary of all metadata features
        """
        logger.debug("Generating all metadata features")

        table1 = processed_fields.get('table1', {})
        table2 = processed_fields.get('table2', {})
        monitored_account = processed_fields.get('monitored_account', {})

        user_id = table1.get('user_id', '')
        transaction_datetime = table1.get('transaction_normalized_datetime', datetime.utcnow().isoformat())
        transaction_key = table1.get('transaction_key')
        normalized_amount = table1.get('normalized_original_amount')  # Now using actual amount field

        # Get routing number from monitored_account data (preferred) or table2
        routing_number = monitored_account.get('routing_number') or table2.get('routing_number')

        # Get payee keys from table2
        payee_account_key = table2.get('payee_account_key')

        metadata = {
            'transaction_velocity_1h': self.generate_transaction_velocity_1h(user_id, transaction_datetime),
            'transaction_velocity_24h': self.generate_transaction_velocity_24h(user_id, transaction_datetime),
            'transaction_velocity_7d': self.generate_transaction_velocity_7d(user_id, transaction_datetime),
            'amount_deviation_score': self.generate_amount_deviation_score(user_id, normalized_amount),
            'time_anomaly_score': self.generate_time_anomaly_score(transaction_datetime, user_id),
            'geographic_risk_score': self.generate_geographic_risk_score(routing_number),
            'routing_number_risk_score': self.generate_routing_number_risk_score(routing_number),
            'account_age_days': self.generate_account_age_days(user_id, transaction_datetime),
            'payee_first_time_flag': self.generate_payee_first_time_flag(user_id, payee_account_key),
            'cross_channel_activity_count': self.generate_cross_channel_activity_count(user_id, transaction_datetime),
            'sequential_pattern_score': self.generate_sequential_pattern_score(user_id, transaction_key),
            'rounded_amount_flag': self.generate_rounded_amount_flag(normalized_amount),
        }

        logger.debug(f"All metadata generated: {metadata}")
        return metadata

    # ============================================================================
    # PROFILE GENERATION METHODS (for profiles table)
    # Simulates production application's profiling behavior
    # ============================================================================

    def generate_user_behavioral_profile(self, user_id: str, processed_fields: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate behavioral profile for a user based on their transaction history.
        Simulates production profiling for AI model training.
        """
        logger.debug(f"Generating user behavioral profile for {user_id}")

        table1 = processed_fields.get('table1', {})

        # Query user's recent transaction history
        user_transactions = self.db_session.query(Transaction).filter(
            Transaction.user_id == user_id
        ).order_by(Transaction.transaction_normalized_datetime.desc()).limit(100).all()

        if not user_transactions:
            logger.debug("No transaction history for user behavioral profile")
            return {}

        # Calculate behavioral metrics
        amounts = [t.normalized_original_amount for t in user_transactions if t.normalized_original_amount is not None]
        channels = [t.channel for t in user_transactions if t.channel is not None]
        transaction_types = [t.transaction_type for t in user_transactions if t.transaction_type is not None]

        # Time-of-day patterns (hour distribution)
        hours_of_day = []
        for t in user_transactions:
            if t.transaction_normalized_datetime:
                try:
                    trx_time = parser.parse(t.transaction_normalized_datetime)
                    hours_of_day.append(trx_time.hour)
                except:
                    pass

        profile_data = {
            # Amount patterns
            'avg_transaction_amount': round(sum(amounts) / len(amounts), 2) if amounts else 0.0,
            'min_amount': round(min(amounts), 2) if amounts else 0.0,
            'max_amount': round(max(amounts), 2) if amounts else 0.0,
            'stddev_amount': round(float(math.sqrt(sum((x - sum(amounts)/len(amounts))**2 for x in amounts) / len(amounts))), 2) if len(amounts) > 1 else 0.0,

            # Channel patterns
            'typical_channels': list(set(channels)),
            'primary_channel': max(set(channels), key=channels.count) if channels else None,
            'channel_diversity': len(set(channels)),

            # Transaction type patterns
            'typical_transaction_types': list(set(transaction_types)),
            'primary_transaction_type': max(set(transaction_types), key=transaction_types.count) if transaction_types else None,

            # Time patterns
            'typical_hours': list(set(hours_of_day)),
            'most_common_hour': max(set(hours_of_day), key=hours_of_day.count) if hours_of_day else None,

            # Frequency
            'transaction_frequency_7d': len([t for t in user_transactions if t.created_at >= datetime.utcnow() - timedelta(days=7)]),
            'total_transactions': len(user_transactions),
        }

        logger.debug(f"User behavioral profile generated: {profile_data}")
        return profile_data

    def generate_data_quality_profile(self, processed_fields: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate data quality profile analyzing field completeness and validity.
        Helps monitor data quality for model training.
        """
        logger.debug("Generating data quality profile")

        # Analyze all tables for data quality
        all_fields = {}
        for table_name, table_data in processed_fields.items():
            if isinstance(table_data, dict):
                all_fields.update({f"{table_name}.{k}": v for k, v in table_data.items()})

        total_fields = len(all_fields)
        null_fields = sum(1 for v in all_fields.values() if v is None)
        populated_fields = total_fields - null_fields

        profile_data = {
            'total_fields': total_fields,
            'populated_fields': populated_fields,
            'null_fields': null_fields,
            'completeness_score': round(populated_fields / total_fields, 3) if total_fields > 0 else 0.0,
            'field_details': {
                k: {
                    'is_null': v is None,
                    'data_type': type(v).__name__ if v is not None else 'NoneType',
                    'value_length': len(str(v)) if v is not None else 0
                }
                for k, v in list(all_fields.items())[:20]  # Sample first 20 fields to avoid huge JSON
            }
        }

        logger.debug(f"Data quality profile generated: completeness={profile_data['completeness_score']}")
        return profile_data

    def generate_statistical_profile(self, entity_type: str, entity_id: str, processed_fields: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate statistical profile for numeric fields.
        Provides distribution analysis for model training.
        """
        logger.debug(f"Generating statistical profile for {entity_type}:{entity_id}")

        table1 = processed_fields.get('table1', {})

        if entity_type == 'transaction_type':
            # Get all transactions of this type
            transactions = self.db_session.query(Transaction).filter(
                Transaction.transaction_type == entity_id
            ).limit(100).all()

            amounts = [t.normalized_original_amount for t in transactions if t.normalized_original_amount is not None]

            if amounts:
                sorted_amounts = sorted(amounts)
                profile_data = {
                    'count': len(amounts),
                    'min': round(min(amounts), 2),
                    'max': round(max(amounts), 2),
                    'mean': round(sum(amounts) / len(amounts), 2),
                    'median': round(sorted_amounts[len(sorted_amounts)//2], 2),
                    'percentile_25': round(sorted_amounts[len(sorted_amounts)//4], 2) if len(sorted_amounts) >= 4 else 0.0,
                    'percentile_75': round(sorted_amounts[3*len(sorted_amounts)//4], 2) if len(sorted_amounts) >= 4 else 0.0,
                    'stddev': round(float(math.sqrt(sum((x - sum(amounts)/len(amounts))**2 for x in amounts) / len(amounts))), 2) if len(amounts) > 1 else 0.0,
                }
            else:
                profile_data = {'count': 0, 'note': 'No data available'}

        elif entity_type == 'channel':
            # Get all transactions for this channel
            transactions = self.db_session.query(Transaction).filter(
                Transaction.channel == entity_id
            ).limit(100).all()

            amounts = [t.normalized_original_amount for t in transactions if t.normalized_original_amount is not None]

            profile_data = {
                'transaction_count': len(transactions),
                'unique_users': len(set(t.user_id for t in transactions if t.user_id)),
                'avg_amount': round(sum(amounts) / len(amounts), 2) if amounts else 0.0,
            }

        else:
            profile_data = {'note': f'Statistical profiling not configured for entity_type: {entity_type}'}

        logger.debug(f"Statistical profile generated: {profile_data}")
        return profile_data

    def generate_anomaly_profile(self, user_id: str, processed_fields: Dict[str, Any], metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate anomaly detection profile combining multiple risk indicators.
        Identifies outliers and unusual patterns for fraud detection.
        """
        logger.debug(f"Generating anomaly profile for user {user_id}")

        # Combine metadata scores into overall anomaly assessment
        risk_scores = {
            'amount_deviation': metadata.get('amount_deviation_score', 0.0),
            'time_anomaly': metadata.get('time_anomaly_score', 0.0),
            'geographic_risk': metadata.get('geographic_risk_score', 0.0),
            'routing_risk': metadata.get('routing_number_risk_score', 0.0),
            'sequential_pattern': metadata.get('sequential_pattern_score', 0.0),
        }

        # Calculate overall anomaly score (weighted average)
        weights = {
            'amount_deviation': 0.3,
            'time_anomaly': 0.15,
            'geographic_risk': 0.2,
            'routing_risk': 0.2,
            'sequential_pattern': 0.15,
        }

        overall_score = sum(risk_scores[k] * weights[k] for k in risk_scores.keys())

        # Determine risk level
        if overall_score >= 0.7:
            risk_level = 'HIGH'
        elif overall_score >= 0.4:
            risk_level = 'MEDIUM'
        else:
            risk_level = 'LOW'

        profile_data = {
            'overall_anomaly_score': round(overall_score, 3),
            'risk_level': risk_level,
            'individual_scores': risk_scores,
            'flags': {
                'first_time_payee': metadata.get('payee_first_time_flag', False),
                'rounded_amount': metadata.get('rounded_amount_flag', False),
                'high_velocity': metadata.get('transaction_velocity_1h', 0) > 5,
                'multi_channel': metadata.get('cross_channel_activity_count', 0) > 2,
            },
            'recommendation': 'REVIEW' if risk_level == 'HIGH' else 'MONITOR' if risk_level == 'MEDIUM' else 'ALLOW'
        }

        logger.debug(f"Anomaly profile generated: risk_level={risk_level}, score={overall_score:.3f}")
        return profile_data

    def generate_all_profiles(self, transaction_data: Dict[str, Any], processed_fields: Dict[str, Any], metadata: Dict[str, Any]) -> list:
        """
        Generate all profile types for the transaction.
        Returns a list of profile records to be inserted into the profiles table.

        Args:
            transaction_data: Raw transaction JSON
            processed_fields: Processed field data from FieldProcessor
            metadata: Generated metadata from generate_all_metadata()

        Returns:
            List of profile dictionaries ready for database insertion
        """
        logger.debug("Generating all profiles")

        table1 = processed_fields.get('table1', {})
        user_id = table1.get('user_id', '')
        account_key = table1.get('account_key', '')
        transaction_type = table1.get('transaction_type', '')
        channel = table1.get('channel', '')
        transaction_datetime = table1.get('transaction_normalized_datetime', datetime.utcnow().isoformat())

        try:
            trx_time = parser.parse(transaction_datetime)
        except:
            trx_time = datetime.utcnow()

        profiles = []

        # 1. User Behavioral Profile
        if user_id:
            behavioral_profile = self.generate_user_behavioral_profile(user_id, processed_fields)
            if behavioral_profile:
                profiles.append({
                    'profile_type': 'behavioral',
                    'entity_type': 'user',
                    'entity_id': user_id,
                    'profile_data': behavioral_profile,
                    'analysis_period_start': trx_time - timedelta(days=90),
                    'analysis_period_end': trx_time,
                    'records_analyzed': behavioral_profile.get('total_transactions', 0)
                })

        # 2. Data Quality Profile
        quality_profile = self.generate_data_quality_profile(processed_fields)
        if quality_profile:
            profiles.append({
                'profile_type': 'data_quality',
                'entity_type': 'transaction',
                'entity_id': table1.get('transaction_key', 'unknown'),
                'profile_data': quality_profile,
                'analysis_period_start': trx_time,
                'analysis_period_end': trx_time,
                'records_analyzed': 1
            })

        # 3. Statistical Profile for Transaction Type
        if transaction_type:
            statistical_profile = self.generate_statistical_profile('transaction_type', transaction_type, processed_fields)
            if statistical_profile:
                profiles.append({
                    'profile_type': 'statistical',
                    'entity_type': 'transaction_type',
                    'entity_id': transaction_type,
                    'profile_data': statistical_profile,
                    'analysis_period_start': trx_time - timedelta(days=30),
                    'analysis_period_end': trx_time,
                    'records_analyzed': statistical_profile.get('count', 0)
                })

        # 4. Statistical Profile for Channel
        if channel:
            channel_profile = self.generate_statistical_profile('channel', channel, processed_fields)
            if channel_profile:
                profiles.append({
                    'profile_type': 'statistical',
                    'entity_type': 'channel',
                    'entity_id': channel,
                    'profile_data': channel_profile,
                    'analysis_period_start': trx_time - timedelta(days=30),
                    'analysis_period_end': trx_time,
                    'records_analyzed': channel_profile.get('transaction_count', 0)
                })

        # 5. Anomaly Profile
        if user_id:
            anomaly_profile = self.generate_anomaly_profile(user_id, processed_fields, metadata)
            if anomaly_profile:
                profiles.append({
                    'profile_type': 'anomaly',
                    'entity_type': 'user',
                    'entity_id': user_id,
                    'profile_data': anomaly_profile,
                    'analysis_period_start': trx_time,
                    'analysis_period_end': trx_time,
                    'records_analyzed': 1
                })

        logger.info(f"Generated {len(profiles)} profiles for transaction")
        return profiles
