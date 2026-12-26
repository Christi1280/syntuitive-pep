"""privacy, consent, email queue, school suspension and first-save keys

Only adds tables and columns and lets three links be empty. No existing row is removed, and the one value it fills in
is how each earlier consent was given, which `basis` already states. Safe to run before the new version starts,
because the previous version ignores everything here.

Revision ID: 4c1d7a90e2b6
Revises: beb2ec387363
Create Date: 2026-12-26 09:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = '4c1d7a90e2b6'
down_revision = 'beb2ec387363'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('erasure',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('subject', sa.Integer(), nullable=False),
        sa.Column('digest', sa.Text(), nullable=False, unique=True),
        sa.Column('created', sa.Float(), nullable=False))
    op.create_index('ix_erasure_created', 'erasure', ['created'])
    op.create_table('heartbeat',
        sa.Column('name', sa.Text(), primary_key=True),
        sa.Column('at', sa.Float(), nullable=False),
        sa.Column('detail', sa.JSON()))
    op.create_table('mail',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('account.id', ondelete='RESTRICT')),
        sa.Column('ticket_id', sa.Integer(), sa.ForeignKey('ticket.id', ondelete='SET NULL')),
        sa.Column('recipient', sa.Text()),
        sa.Column('seed', sa.Text()),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('created', sa.Float(), nullable=False),
        sa.Column('due', sa.Float(), nullable=False),
        sa.Column('expires', sa.Float(), nullable=False),
        sa.Column('finished', sa.Float()),
        sa.Column('error', sa.Text()),
        sa.CheckConstraint("status IN ('pending','sending','sent','failed','expired')", name='mail_status'))
    for name, columns in [('ix_mail_created', ['created']), ('ix_mail_finished', ['finished']), ('ix_mail_queue', ['status', 'due']),
                          ('ix_mail_ticket_id', ['ticket_id']), ('ix_mail_user_id', ['user_id'])]:
        op.create_index(name, 'mail', columns)
    op.create_table('privacy_request',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('reference', sa.Text(), nullable=False, unique=True),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('status', sa.Text(), nullable=False),
        sa.Column('source', sa.Text(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('account.id', ondelete='RESTRICT')),
        sa.Column('username', sa.Text()),
        sa.Column('contact', sa.Text()),
        sa.Column('details', sa.Text()),
        sa.Column('created', sa.Float(), nullable=False),
        sa.Column('confirmed', sa.Float()),
        sa.Column('identity', sa.Text()),
        sa.Column('verified', sa.Float()),
        sa.Column('closed', sa.Float()),
        sa.Column('outcome', sa.Text()),
        sa.Column('handler_id', sa.Integer(), sa.ForeignKey('account.id', ondelete='RESTRICT')),
        sa.CheckConstraint("kind IN ('access','export','correction','deletion','withdrawal')", name='privacy_kind'),
        sa.CheckConstraint("status IN ('new','open','verified','completed','declined','expired')", name='privacy_status'))
    for column in ('closed', 'created', 'handler_id', 'user_id'):
        op.create_index(f'ix_privacy_request_{column}', 'privacy_request', [column])

    op.add_column('school', sa.Column('suspended', sa.Float()))
    op.add_column('school', sa.Column('figures', sa.JSON()))
    op.add_column('account', sa.Column('hold', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('ticket', sa.Column('seen', sa.Float()))
    for name in ('method', 'version', 'notice', 'guardian', 'relationship', 'contact', 'checked_by', 'reason'):
        op.add_column('consent', sa.Column(name, sa.Text()))
    for name in ('reviewed', 'withdrawn'):
        op.add_column('consent', sa.Column(name, sa.Float()))
    op.add_column('consent', sa.Column('review', sa.Text(), nullable=False, server_default='pending'))
    op.execute("UPDATE consent SET method = CASE WHEN basis LIKE 'School authority%%' THEN 'school' "
               "WHEN basis LIKE 'Guardian confirmed via email%%' THEN 'email' END")
    op.add_column('membership', sa.Column('invitee', sa.Text()))
    # Invitations now name the username that was typed. Those already waiting get theirs from the account.
    op.execute("UPDATE membership SET invitee = (SELECT username FROM account WHERE account.id = membership.user_id) "
               "WHERE status = 'invited'")
    op.add_column('definition', sa.Column('origin', sa.Text()))
    with op.batch_alter_table('consent') as batch:
        batch.create_check_constraint('consent_review', "review IN ('pending','accepted','declined')")
    with op.batch_alter_table('definition') as batch:
        batch.create_unique_constraint('definition_origin', ['owner_id', 'origin'])
    for table, column in (('membership', 'user_id'), ('room', 'owner_id'), ('mark', 'teacher_id')):
        with op.batch_alter_table(table) as batch:
            batch.alter_column(column, existing_type=sa.Integer(), nullable=True)
    with op.batch_alter_table('membership') as batch:
        batch.create_unique_constraint('membership_invitee', ['school_id', 'invitee'])


def downgrade():
    """Only for a deployment that has just been rolled back. Later consent details and privacy requests are lost.

    It stops, changing nothing, once an erased teacher or an unmatched invitation has left a link empty, because the
    earlier schema cannot hold those rows. Restore a backup instead.
    """
    connection = op.get_bind()
    for table, column in (('membership', 'user_id'), ('room', 'owner_id'), ('mark', 'teacher_id')):
        if connection.scalar(sa.text(f'SELECT count(*) FROM {table} WHERE {column} IS NULL')):
            raise RuntimeError(f'Cannot downgrade: {table}.{column} is empty in some rows.')
    if connection.scalar(sa.text('SELECT count(*) FROM erasure')):
        raise RuntimeError('Cannot downgrade: the list of erased accounts protects restored backups.')
    for table, column in (('membership', 'user_id'), ('room', 'owner_id'), ('mark', 'teacher_id')):
        with op.batch_alter_table(table) as batch:
            batch.alter_column(column, existing_type=sa.Integer(), nullable=False)
    with op.batch_alter_table('membership') as batch:
        batch.drop_constraint('membership_invitee', type_='unique')
    with op.batch_alter_table('definition') as batch:
        batch.drop_constraint('definition_origin', type_='unique')
        batch.drop_column('origin')
    with op.batch_alter_table('consent') as batch:
        batch.drop_constraint('consent_review', type_='check')
        for name in ('review', 'withdrawn', 'reviewed', 'reason', 'checked_by', 'contact', 'relationship', 'guardian', 'notice',
                     'version', 'method'):
            batch.drop_column(name)
    for table, column in (('membership', 'invitee'), ('ticket', 'seen'), ('account', 'hold'), ('school', 'suspended'), ('school', 'figures')):
        with op.batch_alter_table(table) as batch:
            batch.drop_column(column)
    for table in ('privacy_request', 'mail', 'heartbeat', 'erasure'):
        op.drop_table(table)
