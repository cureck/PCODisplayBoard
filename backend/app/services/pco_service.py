"""Planning Center Online API Integration"""
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class PCOService:
    """Service for interacting with Planning Center Online API"""

    def __init__(self):
        self.base_url = "https://api.planningcenteronline.com/services/v2"
        self.auth = (settings.PCO_CLIENT_ID, settings.PCO_CLIENT_SECRET)
        self.headers = {
            'X-PCO-API-Version': '2023-08-01'
        }

    async def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make an authenticated request to PCO API"""
        url = f"{self.base_url}/{endpoint}"

        # Merge headers
        headers = {**self.headers, **kwargs.pop('headers', {})}

        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=url,
                auth=self.auth,
                headers=headers,
                timeout=30.0,
                **kwargs
            )
            response.raise_for_status()
            return response.json()

    async def _request_all_pages(self, endpoint: str, params: Dict = None) -> List[Dict[str, Any]]:
        """Fetch all pages of a paginated endpoint"""
        all_data = []
        url = f"{self.base_url}/{endpoint}"

        if params is None:
            params = {}

        # Set per_page to maximum
        params['per_page'] = 100

        async with httpx.AsyncClient() as client:
            while url:
                response = await client.get(
                    url,
                    auth=self.auth,
                    headers=self.headers,
                    params=params if url == f"{self.base_url}/{endpoint}" else None,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()

                # Add items from this page
                all_data.extend(data.get('data', []))

                # Check for next page
                links = data.get('links', {})
                url = links.get('next')

                # Clear params for subsequent requests (they're in the URL)
                params = None

        return all_data

    async def get_service_types(self) -> List[Dict[str, Any]]:
        """Fetch all service types from PCO with pagination"""
        try:
            logger.info("Fetching service types from PCO...")
            result = await self._request_all_pages("service_types")
            logger.info(f"Successfully fetched {len(result)} service types from PCO")
            return result
        except Exception as e:
            logger.error(f"Error fetching service types from PCO: {e}", exc_info=True)
            raise

    async def get_service_type(self, service_type_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a specific service type from PCO"""
        try:
            data = await self._request("GET", f"service_types/{service_type_id}")
            return data.get("data")
        except Exception as e:
            print(f"Error fetching service type {service_type_id} from PCO: {e}")
            return None

    async def get_teams(self, service_type_id: str) -> List[Dict[str, Any]]:
        """Fetch teams for a service type with pagination"""
        try:
            return await self._request_all_pages(f"service_types/{service_type_id}/teams")
        except Exception as e:
            logger.error(f"Error fetching teams from PCO: {e}")
            return []

    async def get_team_positions(self, service_type_id: str, team_id: str) -> List[Dict[str, Any]]:
        """Fetch positions for a team with pagination"""
        try:
            return await self._request_all_pages(
                f"service_types/{service_type_id}/teams/{team_id}/team_positions"
            )
        except Exception as e:
            logger.error(f"Error fetching team positions from PCO: {e}")
            return []

    async def get_plans(
        self,
        service_type_id: str,
        plans_per_type: int = 10
    ) -> List[Dict[str, Any]]:
        """Fetch upcoming plans (schedules) for a service type"""
        try:
            params = {
                'filter': 'future',
                'order': 'sort_date',
                'per_page': min(plans_per_type, 100)
            }

            return await self._request_all_pages(
                f"service_types/{service_type_id}/plans",
                params=params
            )
        except Exception as e:
            logger.error(f"Error fetching plans from PCO: {e}")
            return []

    async def get_plan(
        self,
        service_type_id: str,
        plan_id: str
    ) -> Optional[Dict[str, Any]]:
        """Fetch a specific plan by ID"""
        try:
            data = await self._request("GET", f"service_types/{service_type_id}/plans/{plan_id}")
            return data.get("data")
        except Exception as e:
            logger.error(f"Error fetching plan {plan_id} from PCO: {e}")
            return None

    async def get_plans_with_filter(
        self,
        service_type_id: str,
        filter_type: str = 'past',
        lookback_days: Optional[int] = None,
        per_page: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Fetch plans with custom filters (for historical data sync)

        Args:
            service_type_id: PCO service type ID
            filter_type: 'past', 'future', 'no_filter', or 'after'
            lookback_days: How many days back to fetch (for 'past' or 'after' filters)
            per_page: Results per page

        Returns:
            List of plan dictionaries
        """
        try:
            params = {
                'order': '-sort_date',  # Most recent first
                'per_page': min(per_page, 100)
            }

            # Set filter
            if filter_type in ['past', 'future']:
                params['filter'] = filter_type
            elif filter_type == 'after' and lookback_days:
                # Get plans after a specific date
                from datetime import datetime, timedelta
                cutoff_date = datetime.now() - timedelta(days=lookback_days)
                params['filter'] = 'after'
                params['after'] = cutoff_date.strftime('%Y-%m-%d')
            elif filter_type == 'no_filter':
                # No filter - get all plans
                pass

            logger.info(f"Fetching plans for service type {service_type_id} with filter: {filter_type}, lookback: {lookback_days} days")

            return await self._request_all_pages(
                f"service_types/{service_type_id}/plans",
                params=params
            )
        except Exception as e:
            logger.error(f"Error fetching plans with filter from PCO: {e}")
            return []

    async def get_plan_times(self, service_type_id: str, plan_id: str) -> List[Dict[str, Any]]:
        """Fetch service times for a plan"""
        try:
            return await self._request_all_pages(
                f"service_types/{service_type_id}/plans/{plan_id}/plan_times"
            )
        except Exception as e:
            logger.error(f"Error fetching plan times from PCO: {e}")
            return []

    async def get_plan_people(
        self,
        service_type_id: str,
        plan_id: str
    ) -> List[Dict[str, Any]]:
        """Fetch people assigned to a plan with pagination"""
        try:
            # Include team_position relationship to get position data
            params = {
                'include': 'team_position'
            }
            print(f"\n==== FETCHING TEAM MEMBERS WITH PARAMS: {params} ====\n")
            return await self._request_all_pages(
                f"service_types/{service_type_id}/plans/{plan_id}/team_members",
                params=params
            )
        except Exception as e:
            logger.error(f"Error fetching plan people from PCO: {e}")
            return []

    async def test_connection(self) -> bool:
        """Test if PCO credentials are valid"""
        try:
            await self._request("GET", "service_types?per_page=1")
            return True
        except Exception:
            return False


# Singleton instance
_pco_service = None


def get_pco_service() -> PCOService:
    """Get or create PCO service instance"""
    global _pco_service
    if _pco_service is None:
        _pco_service = PCOService()
    return _pco_service
