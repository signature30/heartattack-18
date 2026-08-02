# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError
from datetime import datetime, time

class PosBranch(models.Model):
    _name = 'pos.branch'
    _description = 'POS Branch'
    _order = 'name'

    name = fields.Char(string='Branch Name', required=True)
    active = fields.Boolean(string='Active', default=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )
    pos_config_ids = fields.One2many(
        'pos.config',
        'branch_id',
        string='POS Configurations'
    )
    pos_config_count = fields.Integer(
        string='POS Count',
        compute='_compute_pos_config_count'
    )

    # Tracking Number Sequence Fields
    start_sequence = fields.Integer(
        string='Start Sequence',
        default=1,
        help='Starting number for tracking number sequence'
    )
    end_sequence = fields.Integer(
        string='End Sequence',
        default=999,
        help='Ending number for tracking number sequence. After reaching this, sequence restarts.'
    )
    day_start = fields.Float(
        string='Day Start Time',
        default=0.0,
        help='Time when the sequence should reset (e.g., 6.0 for 6:00 AM). Format: hours.minutes as decimal (6.5 = 6:30 AM)'
    )
    current_sequence = fields.Integer(
        string='Current Sequence',
        default=1,
        help='Current sequence number for tracking'
    )
    last_reset_date = fields.Date(
        string='Last Reset Date',
        help='Last date when sequence was reset'
    )

    # Daily Sequence Fields
    current_daily_sequence = fields.Integer(
        string='Current Daily Sequence',
        default=1,
        help='Current daily sequence number (resets daily at day_start)'
    )
    last_daily_reset_date = fields.Date(
        string='Last Daily Reset Date',
        help='Last date when daily sequence was reset'
    )

    @api.depends('pos_config_ids')
    def _compute_pos_config_count(self):
        for branch in self:
            branch.pos_config_count = len(branch.pos_config_ids)

    @api.constrains('start_sequence', 'end_sequence')
    def _check_sequence_range(self):
        for branch in self:
            if branch.start_sequence and branch.end_sequence:
                if branch.start_sequence >= branch.end_sequence:
                    raise ValidationError('Start Sequence must be less than End Sequence!')
                if branch.start_sequence < 0:
                    raise ValidationError('Start Sequence must be a positive number!')

    def _should_reset_sequence(self):
        """Check if sequence should be reset based on day_start time"""
        self.ensure_one()
        if not self.day_start:
            return False

        now = fields.Datetime.now()
        today = now.date()

        # Convert day_start float to time (e.g., 6.5 = 6:30 AM)
        hours = int(self.day_start)
        minutes = int((self.day_start - hours) * 60)
        day_start_time = time(hours, minutes)

        # Combine today's date with day_start time
        reset_datetime = datetime.combine(today, day_start_time)

        # If we haven't reset today and current time is past the reset time
        if self.last_reset_date != today and now >= reset_datetime:
            return True

        # If last reset was yesterday or earlier
        if self.last_reset_date and self.last_reset_date < today:
            # Check if we're past the reset time today
            if now.time() >= day_start_time:
                return True

        return False

    def get_next_tracking_number(self):
        """Get the next tracking number and update the sequence"""
        self = self.sudo()
        self.ensure_one()
        # Lock row to prevent concurrent access (race condition fix)
        self._cr.execute('SELECT id FROM pos_branch WHERE id = %s FOR UPDATE', [self.id])
        self.invalidate_recordset(['current_sequence', 'last_reset_date'])

        # Check if we need to reset based on day_start
        if self._should_reset_sequence():
            self.write({
                'current_sequence': self.start_sequence,
                'last_reset_date': fields.Date.today()
            })

        # Get current number
        current = self.current_sequence

        # Calculate next number (cycle back to start if we reached end)
        if current >= self.end_sequence:
            next_num = self.start_sequence
        else:
            next_num = current + 1

        # Update the sequence
        self.write({'current_sequence': next_num})

        return current

    def _should_reset_daily_sequence(self):
        """Check if daily sequence should be reset based on day_start time"""
        self.ensure_one()
        if not self.day_start:
            return False

        now = fields.Datetime.now()
        today = now.date()

        # Convert day_start float to time (e.g., 6.5 = 6:30 AM)
        hours = int(self.day_start)
        minutes = int((self.day_start - hours) * 60)
        day_start_time = time(hours, minutes)

        # Combine today's date with day_start time
        reset_datetime = datetime.combine(today, day_start_time)

        # If we haven't reset today and current time is past the reset time
        if self.last_daily_reset_date != today and now >= reset_datetime:
            return True

        # If last reset was yesterday or earlier
        if self.last_daily_reset_date and self.last_daily_reset_date < today:
            # Check if we're past the reset time today
            if now.time() >= day_start_time:
                return True

        return False

    def get_next_daily_tracking_number(self):
        """Get the next daily tracking number (resets daily, no end limit)"""
        self = self.sudo()
        self.ensure_one()
        # Lock row to prevent concurrent access (race condition fix)
        self._cr.execute('SELECT id FROM pos_branch WHERE id = %s FOR UPDATE', [self.id])
        self.invalidate_recordset(['current_daily_sequence', 'last_daily_reset_date'])

        # Check if we need to reset based on day_start
        if self._should_reset_daily_sequence():
            self.write({
                'current_daily_sequence': 1,
                'last_daily_reset_date': fields.Date.today()
            })

        # Get current number
        current = self.current_daily_sequence

        # Calculate next number (no limit, just increment)
        next_num = current + 1

        # Update the sequence
        self.write({'current_daily_sequence': next_num})

        return current

    _sql_constraints = [
        ('name_company_uniq', 'unique(name, company_id)',
         'Branch name must be unique per company!')
    ]

    @api.model
    def _load_pos_data_domain(self, data):
        """Define domain for loading branches in POS"""
        return [('active', '=', True)]

    @api.model
    def _load_pos_data_fields(self, config_id):
        """Define fields to load for pos.branch in POS"""
        return [
            'name',
            'active',
            'company_id',
            'start_sequence',
            'end_sequence',
            'day_start',
            'current_sequence',
            'last_reset_date',
            'current_daily_sequence',
            'last_daily_reset_date'
        ]

    def _load_pos_data(self, data):
        """Load pos.branch data for POS"""
        domain = self._load_pos_data_domain(data)
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        return {
            'data': self.search_read(domain, fields, load=False),
            'fields': fields,
        }

    def get_current_sequence_number(self):
        """Get the current sequence number for this branch (for POS sync)"""
        self = self.sudo()
        self.ensure_one()

        # Check if we need to reset based on day_start
        if self._should_reset_sequence():
            self.write({
                'current_sequence': self.start_sequence,
                'last_reset_date': fields.Date.today()
            })

        return self.current_sequence

    def get_current_daily_sequence_number(self):
        """Get the current daily sequence number for this branch (for POS sync)"""
        self = self.sudo()
        self.ensure_one()

        # Check if we need to reset based on day_start
        if self._should_reset_daily_sequence():
            self.write({
                'current_daily_sequence': 1,
                'last_daily_reset_date': fields.Date.today()
            })

        return self.current_daily_sequence
