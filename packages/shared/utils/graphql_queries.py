"""
Sorare GraphQL查询模板集合
基于官方Schema的标准查询，与docs/sorare-api/query-templates.md保持一致
"""

# 完整球员信息查询 (83字段)
PLAYER_COMPLETE_QUERY = """
query GetPlayerComplete($slug: String!) {
  player(slug: $slug) {
    # === 基础身份信息 ===
    id
    slug
    displayName
    firstName
    lastName
    abbreviatedName
    matchName
    
    # === U23关键字段 (FR3核心) ===
    u23Eligible
    u23EligibleUntil
    age
    birthDate
    birthDay
    
    # === 俱乐部与合同信息 ===
    activeClub {
      id
      name
      displayName
      slug
      country {
        name
        code
      }
    }
    activeClubMembership {
      id
      startDate
      endDate
      contractType
      loanDetails {
        endDate
        parentClub {
          name
        }
      }
    }
    memberships {
      id
      club {
        name
        displayName
      }
      startDate
      endDate
      contractType
    }
    
    # === 位置与技术特征 ===
    anyPositions
    cardPositions
    position
    bestFoot
    height
    weight
    shirtNumber
    
    # === 国籍与地理信息 ===
    country {
      name
      code
      flagUrl
    }
    activeNationalTeam {
      name
      country {
        name
        code
      }
    }
    
    # === 统计与表现数据 ===
    appearances
    seasonAppearances
    averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
    lastFifteenSo5Appearances
    lastFiveSo5Appearances
    lastTenSo5Appearances
    lastFortySo5Appearances
    
    # === 价格与市场数据 ===
    cardPrice(rarity: LIMITED)
    signedAddCardPrice(rarity: LIMITED) {
      price
      signature
    }
    signedDropCardPrice(rarity: LIMITED) {
      price
      signature
    }
    
    # === 伤病与停赛 ===
    activeInjuries {
      id
      startDate
      endDate
      injuryType
      severity
    }
    activeSuspensions {
      id
      startDate
      endDate
      reason
    }
    injuries {
      id
      startDate
      endDate
      injuryType
    }
    suspensions {
      id
      startDate
      endDate
      reason
    }
    
    # === 媒体资源 ===
    avatarPictureUrl
    fullPictureUrl
    squaredPictureUrl
    
    # === 比赛相关 ===
    nextGame(so5FixtureEligible: true) {
      id
      date
      homeTeam {
        name
      }
      awayTeam {
        name
      }
    }
    
    # === 赛季与职业生涯 ===
    currentSeason {
      startYear
      endYear
    }
    careerSeasons {
      startYear
      endYear
      competition {
        name
        displayName
      }
    }
    
    # === 用户交互 ===
    subscriptionsCount
    currentUserSubscription {
      id
      enabled
    }
    
    # === 运动项目 ===
    sport
    
    # === 其他重要字段 ===
    isActive
    optaId
    lastClub {
      name
      displayName
    }
    beforeLastOwningMembership {
      club {
        name
      }
    }
  }
}
"""

# 球员价格历史查询
PLAYER_PRICE_HISTORY_QUERY = """
query GetPlayerPriceHistory($slug: String!, $rarity: Rarity!, $first: Int = 50) {
  player(slug: $slug) {
    id
    displayName
    tokenPrices(
      first: $first
      includePrivateSales: false
    ) {
      nodes {
        id
        price
        currency
        marketType
        timestamp
        source
        rarity
        season
        
        # 交易详情
        offer {
          id
          priceInWei
          currency
          startDate
          endDate
          minSignatureExpirationDate
          actualReceiver {
            ... on User {
              nickname
            }
          }
        }
        
        # 卡片信息
        token {
          id
          assetId
          serialNumber
          rarity
          season
          cardEdition {
            name
            displayName
          }
        }
        
        # 买家/卖家信息
        from {
          ... on User {
            nickname
          }
        }
        to {
          ... on User {
            nickname
          }
        }
      }
      
      pageInfo {
        hasNextPage
        hasPreviousPage
        startCursor
        endCursor
      }
    }
    
    # 当前最低价卡片
    lowestPriceAnyCard(rarity: $rarity, inSeason: true) {
      id
      serialNumber
      rarity
      
      # 实时拍卖信息
      livePrimaryOffer {
        id
        price
        priceInWei
        currency
        minSignatureExpirationDate
        startDate
        endDate
        
        # 拍卖统计
        totalBidsCount
        highestBid {
          amountInWei
          currency
        }
      }
    }
    
    # 卡片供应量统计
    cardSupply {
      season
      supply
      rarity
    }
  }
}
"""

# U23球员发现查询 (FR3专用)
DISCOVER_U23_PLAYERS_QUERY = """
query DiscoverU23Players(
  $competitionSlugs: [String!]
  $positions: [Position!]
  $maxAge: Int = 23
  $pageSize: Int = 20
) {
  searchPlayers(
    refinements: [
      { field: "age", operator: LESS_THAN_OR_EQUAL, values: [{integerValue: $maxAge}] }
      { field: "u23Eligible", operator: EQUAL, values: [{booleanValue: true}] }
      { field: "competitions", operator: EQUAL, values: $competitionSlugs }
      { field: "positions", operator: EQUAL, values: $positions }
    ]
    sorts: [{ field: "averageScore", direction: DESC }]
    pageSize: $pageSize
  ) {
    hits {
      ... on ComposeTeamBenchObjectInterface {
        __typename
        ... on Player {
          # 基础信息
          id
          slug
          displayName
          age
          u23Eligible
          u23EligibleUntil
          
          # 位置与俱乐部
          anyPositions
          activeClub {
            name
            displayName
            competition {
              name
              slug
            }
          }
          
          # 合同风险评估
          activeClubMembership {
            endDate
            contractType
          }
          
          # 表现数据
          averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
          lastFifteenSo5Appearances
          appearances
          seasonAppearances
          
          # 价格数据
          cardPrice(rarity: LIMITED)
          lowestPriceAnyCard(rarity: LIMITED, inSeason: true) {
            livePrimaryOffer {
              price
              currency
            }
          }
          
          # 伤病风险
          activeInjuries {
            id
            severity
            endDate
          }
          
          # 媒体
          avatarPictureUrl
        }
      }
    }
    
    nbHits
    nbPages
    page
  }
}
"""

# 实时价格监控查询 (FR2专用)
MONITOR_PLAYER_PRICES_QUERY = """
query MonitorPlayerPrices($playerIds: [ID!]!, $rarities: [Rarity!]!) {
  # 批量查询多个球员的价格信息
  players: nodes(ids: $playerIds) {
    ... on Player {
      id
      slug
      displayName
      
      # 各稀有度的价格监控
      limitedPrice: cardPrice(rarity: LIMITED)
      rarePrice: cardPrice(rarity: RARE)
      superRarePrice: cardPrice(rarity: SUPER_RARE)
      uniquePrice: cardPrice(rarity: UNIQUE)
      
      # 最新交易价格 - 使用连接查询
      recentPrices: tokenPrices(
        first: 5
        includePrivateSales: false
      ) {
        nodes {
          price
          currency
          timestamp
          marketType
        }
      }
      
      # 当前最低价拍卖
      lowestAuction: lowestPriceAnyCard(rarity: LIMITED, inSeason: true) {
        id
        serialNumber
        livePrimaryOffer {
          id
          price
          priceInWei
          currency
          endDate
          startDate
          totalBidsCount
          
          # 最高出价
          highestBid {
            amountInWei
            currency
            user {
              nickname
            }
          }
        }
      }
      
      # 卡片供应量 (影响价格)
      cardSupply {
        season
        rarity
        supply
      }
    }
  }
}
"""

# 批量数据获取优化查询 (FR1专用)
BULK_PLAYER_DATA_QUERY = """
query BulkPlayerData($ids: [ID!]!, $includePrices: Boolean = false) {
  # 批量节点查询 - 最高效的方式
  players: nodes(ids: $ids) {
    ... on Player {
      # 核心标识
      id
      slug
      displayName
      
      # 关键业务字段
      age
      u23Eligible
      anyPositions
      
      # 俱乐部信息 (轻量级)
      activeClub {
        name
        displayName
        competition {
          name
          slug
        }
      }
      
      # 表现概览
      averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
      appearances
      
      # 条件查询价格 (可选)
      cardPrice(rarity: LIMITED) @include(if: $includePrices)
      
      # 媒体资源
      avatarPictureUrl
      
      # 状态检查
      activeInjuries @include(if: $includePrices) {
        severity
        endDate
      }
    }
  }
}
"""

# 合同信息查询
PLAYER_MEMBERSHIP_HISTORY_QUERY = """
query GetPlayerMembershipHistory($slug: String!) {
  player(slug: $slug) {
    id
    displayName
    
    # 当前合同详情
    activeClubMembership {
      id
      startDate
      endDate
      contractType
      
      # 俱乐部信息
      club {
        id
        name
        displayName
        slug
        country {
          name
          code
        }
        competition {
          name
          displayName
          country {
            name
          }
        }
      }
      
      # 租借详情 (如果适用)
      loanDetails {
        id
        startDate
        endDate
        loanType
        parentClub {
          id
          name
          displayName
        }
        destinationClub {
          id
          name
          displayName
        }
      }
      
      # 合同统计
      appearances
      goals
      assists
      
      # 转会费信息 (如果可用)
      transferFee {
        amount
        currency
      }
    }
    
    # 完整合同历史
    memberships {
      id
      startDate
      endDate
      contractType
      
      club {
        id
        name
        displayName
        slug
        country {
          name
          code
        }
        competition {
          name
          displayName
          tier
        }
      }
      
      # 该合同期间的表现统计
      appearances
      goals
      assists
      
      # 转会详情
      transferFee {
        amount
        currency
      }
      loanDetails {
        startDate
        endDate
        parentClub {
          name
        }
      }
    }
    
    # 俱乐部合同列表 (简化版)
    clubMemberships {
      id
      club {
        name
        displayName
        country {
          name
        }
      }
      startDate
      endDate
    }
  }
}
"""

# 比赛与赛程查询
UPCOMING_GAMES_QUERY = """
query GetUpcomingGames($fromDate: ISO8601DateTime, $toDate: ISO8601DateTime) {
  competitionGames(
    fromDate: $fromDate
    toDate: $toDate
    sport: FOOTBALL
  ) {
    competition {
      id
      name
      displayName
      country {
        name
        code
      }
    }
    
    games {
      id
      date
      status
      
      # 主客队信息
      homeTeam {
        id
        name
        displayName
        pictureUrl
      }
      awayTeam {
        id
        name
        displayName
        pictureUrl
      }
      
      # 比赛结果 (如果已结束)
      homeGoals
      awayGoals
      
      # SO5相关
      so5Fixture {
        id
        slug
        state
        cutOffDate
      }
      
      # 天气信息 (如果可用)
      weather {
        temperature
        conditions
      }
    }
  }
}
"""

# 搜索与筛选查询
SEARCH_PLAYERS_ADVANCED_QUERY = """
query SearchPlayersAdvanced(
  $query: String
  $positions: [String!]
  $competitions: [String!]
  $minAge: Int
  $maxAge: Int
  $minScore: Float
  $maxScore: Float
  $pageSize: Int = 20
) {
  searchPlayers(
    query: $query
    refinements: [
      { field: "positions", operator: EQUAL, values: $positions }
      { field: "competitions", operator: EQUAL, values: $competitions }
      { field: "age", operator: GREATER_THAN_OR_EQUAL, values: [{integerValue: $minAge}] }
      { field: "age", operator: LESS_THAN_OR_EQUAL, values: [{integerValue: $maxAge}] }
      { field: "averageScore", operator: GREATER_THAN_OR_EQUAL, values: [{floatValue: $minScore}] }
      { field: "averageScore", operator: LESS_THAN_OR_EQUAL, values: [{floatValue: $maxScore}] }
    ]
    sorts: [
      { field: "averageScore", direction: DESC }
      { field: "age", direction: ASC }
    ]
    pageSize: $pageSize
  ) {
    hits {
      ... on ComposeTeamBenchObjectInterface {
        __typename
        ... on Player {
          id
          slug
          displayName
          age
          anyPositions
          averageScore(type: LAST_FIFTEEN_SO5_AVERAGE_SCORE)
          activeClub {
            name
            competition {
              name
            }
          }
          avatarPictureUrl
        }
      }
    }
    
    # 搜索统计
    nbHits
    nbPages
    page
  }
}
"""

# 查询常量映射
QUERY_MAP = {
    "GetPlayerComplete": PLAYER_COMPLETE_QUERY,
    "GetPlayerPriceHistory": PLAYER_PRICE_HISTORY_QUERY,
    "DiscoverU23Players": DISCOVER_U23_PLAYERS_QUERY,
    "MonitorPlayerPrices": MONITOR_PLAYER_PRICES_QUERY,
    "BulkPlayerData": BULK_PLAYER_DATA_QUERY,
    "GetPlayerMembershipHistory": PLAYER_MEMBERSHIP_HISTORY_QUERY,
    "GetUpcomingGames": UPCOMING_GAMES_QUERY,
    "SearchPlayersAdvanced": SEARCH_PLAYERS_ADVANCED_QUERY,
}

def get_query(operation_name: str) -> str:
    """获取指定操作的GraphQL查询"""
    if operation_name not in QUERY_MAP:
        raise ValueError(f"Unknown query operation: {operation_name}")
    return QUERY_MAP[operation_name]

def list_available_queries() -> list:
    """获取所有可用查询操作列表"""
    return list(QUERY_MAP.keys())