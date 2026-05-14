import { Box, Chip, Paper, Stack, Typography } from '@mui/material'
import TrendingUpIcon from '@mui/icons-material/TrendingUp'

function MetricTile({ label, value, helper, trend, icon }) {
  return (
    <Paper className="metric-tile" variant="outlined">
      <Stack spacing={1.25}>
        <Stack direction="row" justifyContent="space-between" spacing={1}>
          <Typography variant="overline" color="text.secondary">
            {label}
          </Typography>
          {icon && <Box className="metric-icon">{icon}</Box>}
        </Stack>
        <Stack spacing={0.5}>
          <Typography variant="h4" component="p">
            {value}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {helper}
          </Typography>
        </Stack>
        {trend && (
          <Chip
            className="trend-chip"
            icon={<TrendingUpIcon />}
            label={trend}
            size="small"
          />
        )}
      </Stack>
    </Paper>
  )
}

export default MetricTile
