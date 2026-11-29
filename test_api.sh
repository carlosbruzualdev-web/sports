#!/bin/bash
# Manual API testing script
# Usage: bash test_api.sh

BASE_URL="http://localhost:8000"

echo "🧪 SPORTS BETTING PLATFORM - API TEST SUITE"
echo "==========================================="
echo ""

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test 1: Health check
echo -e "${BLUE}[1] Testing Health Check${NC}"
curl -s -X GET "$BASE_URL/health" | jq .
echo ""

# Test 2: List sports (should be empty initially)
echo -e "${BLUE}[2] List Sports (empty)${NC}"
curl -s -X GET "$BASE_URL/v1/sports" | jq .
echo ""

# Test 3: Create a sport
echo -e "${BLUE}[3] Create Football Sport${NC}"
SPORT_RESPONSE=$(curl -s -X POST "$BASE_URL/v1/sports" \
  -H "Content-Type: application/json" \
  -d '{
    "code": "football",
    "name": "Football",
    "outcome_format": "1X2",
    "is_active": true
  }')
echo "$SPORT_RESPONSE" | jq .
SPORT_ID=$(echo "$SPORT_RESPONSE" | jq -r '.id')
echo "Sport ID: $SPORT_ID"
echo ""

# Test 4: Create another sport
echo -e "${BLUE}[4] Create Basketball Sport${NC}"
SPORT_RESPONSE=$(curl -s -X POST "$BASE_URL/v1/sports" \
  -H "Content-Type: application/json" \
  -d '{
    "code": "basketball",
    "name": "Basketball",
    "outcome_format": "MONEYLINE",
    "is_active": true
  }')
echo "$SPORT_RESPONSE" | jq .
SPORT_ID_BASKETBALL=$(echo "$SPORT_RESPONSE" | jq -r '.id')
echo ""

# Test 5: Get sport by ID
echo -e "${BLUE}[5] Get Sport by ID${NC}"
curl -s -X GET "$BASE_URL/v1/sports/$SPORT_ID" | jq .
echo ""

# Test 6: List sports (should have 2)
echo -e "${BLUE}[6] List Sports (2 sports)${NC}"
curl -s -X GET "$BASE_URL/v1/sports" | jq .
echo ""

# Test 7: Create a league
echo -e "${BLUE}[7] Create Premier League${NC}"
LEAGUE_RESPONSE=$(curl -s -X POST "$BASE_URL/v1/leagues" \
  -H "Content-Type: application/json" \
  -d "{
    \"sport_id\": $SPORT_ID,
    \"code\": \"epl\",
    \"name\": \"English Premier League\",
    \"country\": \"England\",
    \"tier_level\": 1,
    \"is_active\": true
  }")
echo "$LEAGUE_RESPONSE" | jq .
LEAGUE_ID=$(echo "$LEAGUE_RESPONSE" | jq -r '.id')
echo "League ID: $LEAGUE_ID"
echo ""

# Test 8: Create a competitor (team)
echo -e "${BLUE}[8] Create Competitor - Manchester United${NC}"
COMPETITOR_RESPONSE=$(curl -s -X POST "$BASE_URL/v1/competitors" \
  -H "Content-Type: application/json" \
  -d "{
    \"sport_id\": $SPORT_ID,
    \"league_id\": \"$LEAGUE_ID\",
    \"name\": \"Manchester United\",
    \"country\": \"England\",
    \"is_active\": true
  }")
echo "$COMPETITOR_RESPONSE" | jq .
COMPETITOR_HOME=$(echo "$COMPETITOR_RESPONSE" | jq -r '.id')
echo ""

# Test 9: Create another competitor
echo -e "${BLUE}[9] Create Competitor - Liverpool${NC}"
COMPETITOR_RESPONSE=$(curl -s -X POST "$BASE_URL/v1/competitors" \
  -H "Content-Type: application/json" \
  -d "{
    \"sport_id\": $SPORT_ID,
    \"league_id\": \"$LEAGUE_ID\",
    \"name\": \"Liverpool\",
    \"country\": \"England\",
    \"is_active\": true
  }")
echo "$COMPETITOR_RESPONSE" | jq .
COMPETITOR_AWAY=$(echo "$COMPETITOR_RESPONSE" | jq -r '.id')
echo ""

# Test 10: Create an event
echo -e "${BLUE}[10] Create Event - Man United vs Liverpool${NC}"
EVENT_RESPONSE=$(curl -s -X POST "$BASE_URL/v1/events" \
  -H "Content-Type: application/json" \
  -d "{
    \"league_id\": \"$LEAGUE_ID\",
    \"sport_id\": $SPORT_ID,
    \"home_competitor_id\": \"$COMPETITOR_HOME\",
    \"away_competitor_id\": \"$COMPETITOR_AWAY\",
    \"scheduled_start\": \"2024-12-15T15:00:00Z\",
    \"status\": \"scheduled\",
    \"is_live\": false
  }")
echo "$EVENT_RESPONSE" | jq .
EVENT_ID=$(echo "$EVENT_RESPONSE" | jq -r '.id')
echo "Event ID: $EVENT_ID"
echo ""

# Test 11: Get event by ID
echo -e "${BLUE}[11] Get Event by ID${NC}"
curl -s -X GET "$BASE_URL/v1/events/$EVENT_ID" | jq .
echo ""

# Test 12: List upcoming events
echo -e "${BLUE}[12] List Upcoming Events${NC}"
curl -s -X GET "$BASE_URL/v1/events/upcoming?limit=10" | jq .
echo ""

# Test 13: List events by league
echo -e "${BLUE}[13] List Events by League${NC}"
curl -s -X GET "$BASE_URL/v1/events?league_id=$LEAGUE_ID" | jq .
echo ""

# Test 14: Mark event as live
echo -e "${BLUE}[14] Mark Event as Live${NC}"
curl -s -X PATCH "$BASE_URL/v1/events/$EVENT_ID/mark-live" | jq .
echo ""

# Test 15: Update event result
echo -e "${BLUE}[15] Update Event Result${NC}"
curl -s -X PATCH "$BASE_URL/v1/events/$EVENT_ID/result" \
  -H "Content-Type: application/json" \
  -d '{
    "final_result": {
      "home_score": 2,
      "away_score": 1,
      "home_outcome": "win"
    },
    "status_update": "completed"
  }' | jq .
echo ""

# Test 16: List live events
echo -e "${BLUE}[16] List Live Events${NC}"
curl -s -X GET "$BASE_URL/v1/events/live" | jq .
echo ""

echo -e "${GREEN}✅ API Test Suite Complete!${NC}"
echo ""
echo "Tips:"
echo "- Replace sport_id/league_id/etc with actual values from responses"
echo "- Use jq to format JSON responses: curl ... | jq ."
echo "- Check logs: docker-compose logs -f api"
