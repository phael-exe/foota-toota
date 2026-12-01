// O ponto de entrada da biblioteca: as telas importam daqui, nunca de um arquivo interno.
export { cn } from "./lib/cn";
export { pct, iniciais } from "./lib/formato";

export { Icon, type IconProps } from "./components/Icon";
export { ICONS, type IconName } from "./components/icons";
export { Button, type ButtonProps, type ButtonSize, type ButtonVariant } from "./components/Button";
export { StatusChip, type StatusChipProps, type StatusChipTone } from "./components/StatusChip";
export { Alert, type AlertProps } from "./components/Alert";
export { Notice, type NoticeProps } from "./components/Notice";
export { Avatar, type AvatarProps } from "./components/Avatar";
export { ChatMessage, type ChatMessageProps } from "./components/ChatMessage";
export { ChatComposer, type ChatComposerProps } from "./components/ChatComposer";
export {
  ToolActivity,
  type ToolActivityProps,
  type ToolActivityStatus,
} from "./components/ToolActivity";

export { VideoCard, type VideoCardProps } from "./components/VideoCard";
export {
  ConversationList,
  type ConversationItem,
  type ConversationListProps,
} from "./components/ConversationList";

export { TeamBadge, type TeamBadgeProps } from "./components/TeamBadge";
export { FormGuide, type FormGuideProps, type FormResult } from "./components/FormGuide";
export { PredictionBar, type PredictionBarProps } from "./components/PredictionBar";
export {
  MatchCard,
  type MatchCardProps,
  type MatchStatus,
  type MatchTeam,
} from "./components/MatchCard";
export {
  StandingsTable,
  type StandingsRow,
  type StandingsTableProps,
} from "./components/StandingsTable";

export { IconTile, type IconTileProps } from "./components/IconTile";
export { IconButton, type IconButtonProps } from "./components/IconButton";
export { Select, type SelectProps } from "./components/Select";
export { Tag, type TagProps } from "./components/Tag";
export { Cell, type CellProps } from "./components/Cell";
export { KpiCard, type KpiCardProps } from "./components/KpiCard";
export { MiniStat, type MiniStatProps } from "./components/MiniStat";
export { InfoList, type InfoItem, type InfoListProps } from "./components/InfoList";
export { PageHeader, type PageHeaderProps } from "./components/PageHeader";
export {
  Sidebar,
  type SidebarGroup,
  type SidebarItem,
  type SidebarProps,
} from "./components/Sidebar";
export { SectionHeader, type SectionHeaderProps } from "./components/SectionHeader";
export { InsightCard, type InsightCardProps } from "./components/InsightCard";
export { InsightBars, type InsightBar, type InsightBarsProps } from "./components/InsightBars";
export { StatBand, type StatBandItem, type StatBandProps } from "./components/StatBand";
export { HeadToHead, type HeadToHeadGame, type HeadToHeadProps } from "./components/HeadToHead";
export { FactorList, type Factor, type FactorListProps } from "./components/FactorList";
export { GoalTimeline, type GoalTimelineProps, type TimelineGoal } from "./components/GoalTimeline";
export {
  DataTable,
  type DataTableColumn,
  type DataTableProps,
  type DataTableRow,
} from "./components/DataTable";
